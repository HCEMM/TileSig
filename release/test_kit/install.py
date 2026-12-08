"""Install the local test wheel in this kit's .venv, then run CPU smoke tests."""
import argparse
import os
from pathlib import Path
import subprocess
import sys
import venv

ROOT = Path(__file__).resolve().parent


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    profile = parser.add_mutually_exclusive_group()
    profile.add_argument('--base', action='store_true', help='omit optional AnnData/H5AD')
    profile.add_argument('--single-cell', action='store_true', help='test H5AD and Leiden/Louvain extras')
    parser.add_argument('--umap', action='store_true', help='also install optional UMAP')
    parser.add_argument('--skip-pip-upgrade', action='store_true', help='keep the bundled pip version')
    args = parser.parse_args(argv)
    if sys.version_info < (3, 10):
        parser.error('Python >=3.10 is required; Python 3.12 is recommended for this test kit.')
    wheels = sorted((ROOT / 'packages').glob('tilesig-*.whl'))
    if len(wheels) != 1:
        parser.error('Expected exactly one local wheel in packages/. Extract the entire ZIP first.')
    results = ROOT / 'test-results'
    results.mkdir(exist_ok=True)
    log_path = results / 'install.log'
    try:
        with log_path.open('w', encoding='utf-8') as log:
            print('Creating/reusing an isolated .venv in the extracted test kit...')
            venv.EnvBuilder(with_pip=True).create(ROOT / '.venv')
            python = ROOT / '.venv' / ('Scripts/python.exe' if sys.platform == 'win32' else 'bin/python')

            def run(label, command):
                print(label, flush=True)
                log.write('\n' + label + '\n')
                log.flush()
                environment = os.environ.copy()
                environment['PYTHONUTF8'] = '1'
                environment['PYTHONIOENCODING'] = 'utf-8'
                process = subprocess.run(command, cwd=ROOT, stdout=log,
                                         stderr=subprocess.STDOUT, env=environment)
                if process.returncode:
                    raise RuntimeError(f'{label} failed (exit {process.returncode}).')

            if not args.skip_pip_upgrade:
                run('Updating pip (internet required)...', [str(python), '-m', 'pip', 'install', '--upgrade', 'pip'])
            extras = ['single-cell'] if args.single_cell else ([] if args.base else ['h5ad'])
            if args.umap:
                extras.append('umap')
            requirement = str(wheels[0]) + ('[' + ','.join(extras) + ']' if extras else '')
            run('Installing the LOCAL wheel and resolving dependencies...',
                [str(python), '-m', 'pip', 'install', '--upgrade', requirement])
            run('Checking dependency consistency...', [str(python), '-m', 'pip', 'check'])
            command = [str(python), str(ROOT / 'smoke_test.py')]
            if args.base:
                command.append('--base')
            if args.single_cell:
                command.append('--single-cell')
            run('Running small CPU-only export/data tests...', command)
        print('SUCCESS. Open test-results/ and inspect the generated figures.')
        print('Please send test-results/report.json and your visual observations to the sender.')
        return 0
    except Exception as error:
        print(f'Installation/test failed: {error}', file=sys.stderr)
        print(f'Details: {log_path}', file=sys.stderr)
        print('The kit must be writable. Internet is required for dependencies.', file=sys.stderr)
        return 1


if __name__ == '__main__':
    raise SystemExit(main())
