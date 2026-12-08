"""Run the ten concrete examples from any working directory."""
import argparse
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parent


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--base', action='store_true', help='skip the optional H5AD example')
    args = parser.parse_args(argv)
    for script in sorted((ROOT / 'examples').glob('[0-9][0-9]_*.py')):
        if args.base and script.name.startswith('07_'):
            print('SKIP optional H5AD:', script.name, flush=True)
            continue
        print('RUN', script.name, flush=True)
        result = subprocess.run([sys.executable, str(script)], cwd=ROOT)
        if result.returncode:
            print('FAILED:', script.name, file=sys.stderr)
            return result.returncode
    print('Done. Open example-output/.', flush=True)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
