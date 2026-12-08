"""Reject any PyPI payload outside the TileSig API and required metadata."""
from __future__ import annotations

import argparse
import base64
import csv
import email
import hashlib
import io
import json
from pathlib import Path, PurePosixPath
import runpy
import tarfile
import zipfile


ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / 'src/tilesig'
PREPRINT_URL = 'https://doi.org/10.64898/2026.12.03.771100'


def safe_names(names):
    assert len(names) == len(set(names)), 'Duplicate archive paths'
    for name in names:
        path = PurePosixPath(name)
        assert not path.is_absolute() and '..' not in path.parts and '\\' not in name, name


def verify(dist):
    version = runpy.run_path(str(SOURCE / '_version.py'))['__version__']
    expected = {p.relative_to(SOURCE).as_posix(): p.read_bytes()
                for p in SOURCE.rglob('*.py') if '__pycache__' not in p.parts}
    assert expected and '__init__.py' in expected
    wheel = dist / f'tilesig-{version}-py3-none-any.whl'
    sdist = dist / f'tilesig-{version}.tar.gz'
    assert {p.name for p in dist.iterdir() if p.is_file()} == {wheel.name, sdist.name}
    metadata_names = {'METADATA', 'WHEEL', 'top_level.txt', 'RECORD', 'licenses/LICENSE'}
    info_prefix = f'tilesig-{version}.dist-info/'
    with zipfile.ZipFile(wheel) as archive:
        names = archive.namelist()
        safe_names(names)
        assert archive.testzip() is None
        allowed = {'tilesig/' + name for name in expected} | {info_prefix + name for name in metadata_names}
        assert set(names) == allowed, f'Unexpected/missing wheel members: {set(names) ^ allowed}'
        for name, body in expected.items():
            assert archive.read('tilesig/' + name) == body, name
        assert archive.read(info_prefix + 'licenses/LICENSE') == (ROOT / 'LICENSE').read_bytes()
        metadata = email.message_from_bytes(archive.read(info_prefix + 'METADATA'))
        assert metadata['Name'] == 'tilesig' and metadata['Version'] == version
        assert metadata['License'] == 'MIT'
        assert metadata['License-Expression'] is None
        assert metadata['Home-page'] == 'https://tilesig.hcemm.eu'
        assert metadata['Author'] == 'Bence Gatyas, Kolos Nemes, Lorinc S. Pongor'
        assert metadata['Author-email'] == 'lorinc.pongor@hcemm.eu'
        assert metadata['Requires-Python'] == '>=3.10'
        assert metadata['Description-Content-Type'] == 'text/markdown'
        assert f'Preprint, {PREPRINT_URL}' in metadata.get_all('Project-URL')
        description = metadata.get_payload(decode=True).decode('utf-8')
        assert description.strip() == (ROOT / 'PACKAGE_README.md').read_text().strip()
        assert PREPRINT_URL in description
        record_rows = list(csv.reader(io.StringIO(archive.read(info_prefix + 'RECORD').decode())))
        assert len(record_rows) == len(names) and {row[0] for row in record_rows} == set(names)
        for name, digest, size in record_rows:
            if name == info_prefix + 'RECORD':
                assert digest == size == ''
                continue
            data = archive.read(name)
            calculated = base64.urlsafe_b64encode(hashlib.sha256(data).digest()).rstrip(b'=').decode()
            assert digest == 'sha256=' + calculated and int(size) == len(data), name
    source_prefix = 'src/tilesig/'
    egg_prefix = 'src/tilesig.egg-info/'
    project_files = {'pyproject.toml', 'setup.cfg', 'MANIFEST.in', 'PACKAGE_README.md', 'LICENSE', 'CITATION.cff'}
    generated = {'PKG-INFO'} | {egg_prefix + name for name in
        ('PKG-INFO', 'SOURCES.txt', 'dependency_links.txt', 'requires.txt', 'top_level.txt')}
    with tarfile.open(sdist) as archive:
        members = archive.getmembers()
        safe_names([member.name for member in members])
        assert all(member.isfile() or member.isdir() for member in members)
        files = {}
        for member in members:
            assert member.name.split('/')[0] == f'tilesig-{version}'
            if member.isfile():
                files[member.name.split('/', 1)[1]] = archive.extractfile(member).read()
        allowed = {source_prefix + name for name in expected} | project_files | generated
        assert set(files) == allowed, f'Unexpected/missing source members: {set(files) ^ allowed}'
        for name, body in expected.items():
            assert files[source_prefix + name] == body, name
        for name in project_files:
            assert files[name] == (ROOT / name).read_bytes(), name
        metadata = email.message_from_bytes(files['PKG-INFO'])
        assert metadata['Version'] == version and metadata['License'] == 'MIT'
        assert f'Preprint, {PREPRINT_URL}' in metadata.get_all('Project-URL')
        assert PREPRINT_URL in metadata.get_payload(decode=True).decode('utf-8')
        listed = {line for line in files[egg_prefix + 'SOURCES.txt'].decode().splitlines() if line}
        assert listed <= set(files), f'Archive source index includes excluded files: {listed - set(files)}'
    return {'status': 'passed', 'package': 'tilesig', 'version': version,
            'runtime_modules': len(expected), 'wheel_members': len(names), 'sdist_files': len(files),
            'payload_scope': 'API, package and license metadata, and source citation metadata',
            'companions_included': False,
            'artifacts': {p.name: {'bytes': p.stat().st_size,
                                 'sha256': hashlib.sha256(p.read_bytes()).hexdigest()} for p in (wheel, sdist)}}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--dist', type=Path, default=ROOT / 'dist')
    parser.add_argument('--report', type=Path)
    args = parser.parse_args()
    report = verify(args.dist.resolve())
    output = json.dumps(report, indent=2) + '\n'
    if args.report:
        args.report.parent.mkdir(parents=True, exist_ok=True)
        args.report.write_text(output)
    print(output, end='')
