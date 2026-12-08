"""The PyPI source archive contains only API code and build metadata."""

from pathlib import Path, PurePosixPath
import tarfile


ROOT = Path(__file__).resolve().parents[1]


def test_source_archive_ships_only_api_code_and_required_build_metadata():
    archives = list((ROOT / "dist").glob("tilesig-*.tar.gz"))
    assert len(archives) == 1, "Build one current source distribution before this check"
    source = ROOT / "src/tilesig"
    required = {"pyproject.toml", "setup.cfg", "MANIFEST.in", "PACKAGE_README.md", "LICENSE", "CITATION.cff"}
    required.update(path.relative_to(ROOT).as_posix() for path in source.rglob("*.py")
                    if "__pycache__" not in path.parts)
    egg_info = "src/tilesig.egg-info/"
    generated = {"PKG-INFO"}
    generated.update(egg_info + name for name in
                     ("PKG-INFO", "SOURCES.txt", "dependency_links.txt", "requires.txt", "top_level.txt"))
    with tarfile.open(archives[0]) as archive:
        entries = archive.getmembers()
        assert all(member.isfile() or member.isdir() for member in entries)
        assert all(not PurePosixPath(member.name).is_absolute()
                   and ".." not in PurePosixPath(member.name).parts for member in entries)
        assert len({PurePosixPath(member.name).parts[0] for member in entries}) == 1
        files = [member for member in entries if member.isfile()]
        members = {member.name.split("/", 1)[1]: member for member in files}
        assert len(members) == len(files), "The source archive has duplicate file paths"
        assert required <= set(members), "The API source or required build metadata is missing"
        assert set(members) <= required | generated, "The PyPI source archive contains non-API assets"
        for name in required:
            assert archive.extractfile(members[name]).read() == (ROOT / name).read_bytes()
