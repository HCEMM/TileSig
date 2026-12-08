"""Assemble a colleague ZIP from current dist/ artifacts; never uploads anything."""
import argparse
import hashlib
import html
from pathlib import Path, PurePosixPath
import re
import shutil
import tarfile
import zipfile

ROOT = Path(__file__).resolve().parents[1]
NAME = 'tilesig-0.1.0.dev0-test-kit'


def assemble(destination, previews=None, *, with_user_guide=False):
    from markdown_it import MarkdownIt
    destination = Path(destination)
    destination.mkdir(parents=True, exist_ok=True)
    kit = destination / NAME
    if kit.exists():
        raise FileExistsError(f'Choose a clean staging directory: {kit}')
    kit.mkdir()
    template = ROOT / 'release/test_kit'
    ignored = {'.venv', '__pycache__', 'test-results', 'example-output'}
    for path in sorted(template.rglob('*')):
        relative = path.relative_to(template)
        if not path.is_file() or any(part in ignored for part in relative.parts):
            continue
        target = kit / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        if path.suffix == '.cmd':
            target.write_bytes(path.read_text().replace('\r\n', '\n').replace('\n', '\r\n').encode('utf-8'))
        else:
            shutil.copyfile(path, target)

    packages = kit / 'packages'
    packages.mkdir()
    wheel = list((ROOT / 'dist').glob('tilesig-*.whl'))
    sdist = list((ROOT / 'dist').glob('tilesig-*.tar.gz'))
    if len(wheel) != 1 or len(sdist) != 1:
        raise ValueError('Expected exactly one wheel and one sdist in dist/.')
    for path in [*wheel, *sdist, ROOT / 'LICENSE', ROOT / 'CITATION.cff']:
        shutil.copyfile(path, packages / path.name if path in wheel + sdist else kit / path.name)
    workflow = ROOT / 'tools/tilesig-platform-smoke.yml'
    if workflow.is_file():
        shutil.copyfile(workflow, kit / 'platforms' / workflow.name)
    if with_user_guide:
        guide = ROOT / 'docs/book_gallery_en'
        if not (guide / 'index.html').is_file():
            raise FileNotFoundError('The illustrated English User Guide must be built first.')
        shutil.copytree(guide, kit / 'user-guide',
                        ignore=shutil.ignore_patterns('__pycache__', '*.pyc'))

    # Provide inspectable implementation files for API-reference links. Extract
    # regular files only, with explicit traversal checks (works on Python3.10).
    with tarfile.open(sdist[0]) as archive:
        for member in archive.getmembers():
            if not member.isfile():
                continue
            relative = PurePosixPath(member.name)
            if relative.is_absolute() or '..' in relative.parts or len(relative.parts) < 2:
                raise ValueError(f'Unsafe source-archive member: {member.name}')
            target = kit / 'source' / Path(*relative.parts[1:])
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(archive.extractfile(member).read())

    docs = kit / 'docs'
    docs.mkdir()
    names = ['USER_GUIDE.md', 'API_REFERENCE.md', 'CONFIGURATION_REFERENCE.md',
             'R_COMPATIBILITY.md', 'INSTALLATION.md', 'PYPI_RELEASE.md',
             'R_COMPLETION_CONTROLS.md', 'R_COMPLEXHEATMAP_GAPS.md',
             'CLUSTERING_DIMENSION_REDUCTION_INVENTORY.md',
             'API_FUNCTION_R_PARITY_INVENTORY.md', 'ALGORITHM_INTERFACE.md', 'PREPARED_CACHE.md',
             'SINGLE_CELL_DOT_HEATMAP.md', 'SINGLE_HEATMAP_REFERENCE.md',
             'ANNOTATION_REFERENCE.md', 'COMPOSITION_REFERENCE.md', 'LEGENDS_REFERENCE.md',
             'DECORATION_REFERENCE.md', 'EVENTS_REFERENCE.md', 'SETS_REFERENCE.md',
             'PROJECTED_REFERENCE.md', 'LEGEND_STYLE.md', 'REPRODUCTION_BUNDLE.md']
    for name in names:
        text = (ROOT / 'docs' / name).read_text(encoding='utf-8')
        text = text.replace('](QUICK_START_EN.md)', '](../QUICK_START_EN.md)')
        text = text.replace('](../release/test_kit/CODEX_TEST_PROMPT.md)', '](../CODEX_TEST_PROMPT.md)')
        text = re.sub(r'\]\(\.\./((?:examples|workbench)/)', r'](../source/\1', text)
        gallery = '../user-guide/' if with_user_guide else 'https://tilesig.hcemm.eu/'
        text = text.replace('](book_gallery_en/', '](' + gallery)
        (docs / name).write_text(text, encoding='utf-8')
    quick = (ROOT / 'docs/QUICK_START_EN.md').read_text(encoding='utf-8')
    for name in names:
        quick = quick.replace(f']({name})', f'](docs/{name})')
    extra_links = '[Codex platform test prompt](CODEX_TEST_PROMPT.md)'
    if with_user_guide:
        extra_links = '[Illustrated offline User Guide](user-guide/index.html) · ' + extra_links
    title, _, remainder = quick.partition('\n')
    quick = title + '\n\n' + extra_links + '\n' + remainder
    (kit / 'QUICK_START_EN.md').write_text(quick, encoding='utf-8')
    (kit / 'START_HERE.txt').write_text(
        'TileSig — COLLEAGUE TEST KIT\n\n'
        '1. Extract the entire ZIP into a writable folder.\n'
        '2. Open START_HERE.html in your browser for English instructions.\n'
        '3. Install Python 3.12 (64-bit) if needed; internet is required.\n'
        '4. Use your OS launcher described in the guide.\n'
        '5. Send test-results/report.json and visual feedback to the sender.\n\n'
        'Python test prompt: CODEX_TEST_PROMPT.md\n'
        + ('Illustrated offline User Guide: user-guide/index.html\n' if with_user_guide else '')
        + 'Full English manual: docs/USER_GUIDE.html\n'
        'Ten examples and actual synthetic sample files are included.\n'
        'No GPU, GUI or scientific benchmark is automatically run.\n'
        'Windows/macOS native execution awaits colleague feedback.\n', encoding='utf-8')
    shutil.copytree(ROOT / 'examples', kit / 'original_examples',
                    ignore=shutil.ignore_patterns('__pycache__', '*.pyc', '*.log', '.Rhistory', '.Rproj.user',
                                                  'book_gallery', 'test_Rstudio.R', 'test_simplified.R'))
    if previews is not None:
        preview_dir = kit / 'reference-previews'
        preview_dir.mkdir()
        for path in sorted(Path(previews).glob('*.png')):
            shutil.copyfile(path, preview_dir / path.name)
        (preview_dir / 'README.txt').write_text(
            'Generated on local Linux using the same examples and native engine.\n'
            'Reference previews support visual inspection; fonts/dependencies may differ.\n'
            'They are not evidence of Windows/macOS execution.\n', encoding='utf-8')

    renderer = MarkdownIt('commonmark', {'html': False}).enable('table')
    style = ('body{font:16px/1.6 system-ui,sans-serif;max-width:1050px;margin:36px auto;padding:0 24px;color:#202832}'
             'h1,h2,h3{line-height:1.25}h2{margin-top:2em}a{color:#185a9d}'
             'pre{overflow:auto;padding:16px;background:#f2f5f8;border-radius:6px}'
             'code{font-size:.9em}table{border-collapse:collapse;display:block;overflow:auto}'
             'th,td{padding:9px 12px;border:1px solid #d7dfe7;text-align:left}'
             'th{background:#edf2f6}nav{padding:12px;background:#edf2f6}')
    rendered = [kit / 'QUICK_START_EN.md', kit / 'CODEX_TEST_PROMPT.md', *sorted(docs.glob('*.md'))]
    rendered_paths = {path.resolve() for path in rendered}
    for path in rendered:
        text = path.read_text(encoding='utf-8')
        def html_link(match):
            target = match.group(1)
            if '://' not in target and (path.parent / target.split('#')[0]).resolve() in rendered_paths:
                target = re.sub(r'\.md(?=#|$)', '.html', target)
            return '](' + target + ')'
        text = re.sub(r'\]\(([^)]+\.md(?:#[^)]*)?)\)', html_link, text)
        title = text.splitlines()[0].lstrip('# ')
        # markdown-it intentionally omits heading IDs; add GitHub-like anchors
        # so the complete guide's own table of contents remains navigable.
        body = renderer.render(text)
        def heading(match):
            level, inside = match.groups()
            plain = html.unescape(re.sub('<[^>]+>', '', inside)).lower()
            anchor = re.sub(r'[^\w\- ]', '', plain).replace(' ', '-')
            return f'<h{level} id="{html.escape(anchor, quote=True)}">{inside}</h{level}>'
        body = re.sub(r'<h([1-6])>(.*?)</h\1>', heading, body)
        home = '../START_HERE.html' if path.parent == docs else 'START_HERE.html'
        page = ('<!doctype html><html lang="en"><meta charset="utf-8">'
                '<meta name="viewport" content="width=device-width,initial-scale=1">'
                f'<title>{html.escape(title)}</title><style>{style}</style>'
                f'<nav><a href="{home}">Test kit quick start</a></nav><main>{body}</main></html>')
        path.with_suffix('.html').write_text(page, encoding='utf-8')
    shutil.copyfile(kit / 'QUICK_START_EN.html', kit / 'START_HERE.html')

    manifest = []
    for path in sorted(kit.rglob('*')):
        if path.is_file():
            manifest.append(hashlib.sha256(path.read_bytes()).hexdigest() + '  ' + path.relative_to(kit).as_posix())
    (kit / 'SHA256SUMS.txt').write_text('\n'.join(manifest) + '\n', encoding='utf-8')
    archive_path = destination / (NAME + '.zip')
    with zipfile.ZipFile(archive_path, 'w', compression=zipfile.ZIP_DEFLATED,
                         compresslevel=9, strict_timestamps=False) as archive:
        for path in sorted(kit.rglob('*')):
            if path.is_file():
                archive.write(path, Path(NAME) / path.relative_to(kit))
    archive_path.with_suffix('.zip.sha256').write_text(
        hashlib.sha256(archive_path.read_bytes()).hexdigest() + '  ' + archive_path.name + '\n')
    print(archive_path)
    return archive_path


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, default=ROOT / 'releases')
    parser.add_argument('--previews', type=Path)
    parser.add_argument('--with-user-guide', action='store_true', help='include the static illustrated website')
    arguments = parser.parse_args()
    assemble(arguments.out, arguments.previews, with_user_guide=arguments.with_user_guide)
