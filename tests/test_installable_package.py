"""Build/install contracts not covered by source-path based scientific tests."""
from pathlib import Path
import subprocess,sys
try:import tomllib
except ImportError:import tomli as tomllib
ROOT=Path(__file__).resolve().parents[1]


def test_project_metadata_preserves_import_and_optional_contract():
    data=tomllib.loads((ROOT/'pyproject.toml').read_text())
    p=data['project'];assert p['name']=='tilesig'
    assert p['requires-python']=='>=3.10'
    assert {'h5ad','umap','dev'}<=set(p['optional-dependencies'])
    assert 'anndata' not in {d.split('>')[0].lower() for d in p['dependencies']}
    assert data['tool']['setuptools']['packages']['find']['include']==['tilesig*']


def test_public_version_comes_from_one_build_readable_source():
    import tilesig as ts
    from tilesig._version import __version__
    assert ts.__version__==__version__=='0.1.3'
    data=tomllib.loads((ROOT/'pyproject.toml').read_text())
    assert data['tool']['setuptools']['dynamic']['version']['attr']=='tilesig._version.__version__'


def test_examples_are_standalone_installed_import_clients(tmp_path):
    for name in ('basic_heatmap','sparse_heatmap','h5ad_heatmap'):
        path=ROOT/'examples'/(name+'.py')
        assert path.is_file()
        assert 'sys.path' not in path.read_text() and 'PYTHONPATH' not in path.read_text()
        result=subprocess.run([sys.executable,str(path),str(tmp_path/name)],cwd=tmp_path,capture_output=True,text=True)
        assert result.returncode==0,result.stdout+result.stderr
        assert (tmp_path/name/'heatmap.png').is_file()
        assert (tmp_path/name/'heatmap.svg').is_file()
        assert (tmp_path/name/'heatmap.pdf').is_file()


def test_built_wheel_ships_only_native_modules_and_distribution_metadata():
    import email,zipfile
    from packaging.requirements import Requirement
    wheels=list((ROOT/'dist').glob('tilesig-*.whl'))
    assert len(wheels)==1,'Build the local wheel before artifact checks'
    source=ROOT/'src/tilesig'
    with zipfile.ZipFile(wheels[0]) as z:
        names={name for name in z.namelist() if not name.endswith('/')}
        modules={'tilesig/'+path.relative_to(source).as_posix():path
                 for path in source.rglob('*.py') if '__pycache__' not in path.parts}
        metadata_paths=[name for name in names if name.endswith('.dist-info/METADATA')]
        assert len(metadata_paths)==1
        metadata_root=metadata_paths[0].rsplit('/',1)[0]+'/'
        allowed_metadata={metadata_root+name for name in
                          ('METADATA','WHEEL','top_level.txt','RECORD','licenses/LICENSE')}
        assert names==set(modules)|allowed_metadata, 'The PyPI wheel must contain only the API and distribution metadata'
        for name,path in modules.items():
            assert z.read(name)==path.read_bytes()
        assert z.read(metadata_root+'licenses/LICENSE')==(ROOT/'LICENSE').read_bytes()
        metadata=email.message_from_bytes(z.read(metadata_paths[0]))
        assert metadata['Name']=='tilesig'
        assert z.read(next(n for n in names if n.endswith('/top_level.txt'))).split()==[b'tilesig']
        assert metadata['Version']=='0.1.3'
        assert metadata['Home-page']=='https://tilesig.hcemm.eu'
        assert metadata['Author']=='Bence Gatyas, Kolos Nemes, Lorinc S. Pongor'
        assert metadata['Author-email']=='lorinc.pongor@hcemm.eu'
        assert metadata['License']=='MIT'
        assert metadata['License-Expression'] is None
        assert 'Documentation, https://tilesig.hcemm.eu' in metadata.get_all('Project-URL')
        assert 'Preprint, https://doi.org/10.64898/2026.12.03.771100' in metadata.get_all('Project-URL')
        requires=[Requirement(s) for s in metadata.get_all('Requires-Dist')]
        required={r.name.lower() for r in requires if r.marker is None}
        original={s.strip().lower() for s in (ROOT/'workbench/requirements.txt').read_text().splitlines() if s.strip() and not s.startswith('#')}
        assert original<=required
        assert any(r.name=='anndata' and 'h5ad' in str(r.marker) for r in requires)
