"""Run from PyCharm with the interpreter containing TileSig, or invoke directly."""

import argparse
import os

from ide_common import DEFAULT_DATA, DEFAULT_OUTPUT, DEFAULT_SIZE, run_example


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", default=os.environ.get("TILESIG_DATA_PATH", DEFAULT_DATA),
                        help="raw structured fixture with its .json sidecar (generated if missing)")
    parser.add_argument("--output", default=os.environ.get("TILESIG_OUTPUT_PNG", DEFAULT_OUTPUT))
    parser.add_argument("--size", type=int, default=os.environ.get("TILESIG_MATRIX_SIZE", str(DEFAULT_SIZE)))
    parser.add_argument("--show", action="store_true", help="show the completed PNG in Matplotlib")
    args = parser.parse_args()

    result = run_example(args.data, args.output, size=args.size)
    print(f"{result['elapsed_s']:.3f} s  {result['output_png']}")
    if args.show:
        import matplotlib.pyplot as plt

        figure, axes = plt.subplots()
        axes.imshow(plt.imread(result["output_png"]), interpolation="nearest")
        axes.set_axis_off()
        figure.tight_layout(pad=0)
        plt.show()


if __name__ == "__main__":
    main()
