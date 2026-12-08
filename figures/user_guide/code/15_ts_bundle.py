"""Export an inspectable figure archive and verify its saved row order."""
import json
from pathlib import Path
import sys
from zipfile import ZipFile

import numpy as np
import pandas as pd
import tilesig as ts


def export_example(target):
    seed = 14401
    rng = np.random.default_rng(seed)
    windows = ["W1", "W2", "W3", "W4", "W5", "W6", "W7", "W8"]
    channels = ["C1", "C2", "C3", "C4", "C5", "C6"]
    measurements = rng.normal(0.2, 0.1, (len(channels), len(windows)))
    for i in range(len(channels)):
        measurements[i, i:i + 3] += 0.63
    table = pd.DataFrame(measurements.clip(0, 1), index=channels, columns=windows)
    plot = ts.Heatmap(
        table, name="Signal (a.u.)", column_title="Signal across eight windows",
        row_order=["C4", "C5", "C6", "C1", "C2", "C3"],
        col=ts.colorRamp2([0, 0.5, 1], ["#f4f8f8", "#91c4bc", "#126054"]),
        vmin=0, vmax=1, z_score=False, row_cluster=False, col_cluster=False,
        dpi=254, width_mm=77, height_mm=42, rasterized=False, column_names_rot=0,
        row_names_side="left", column_title_gp={"fontsize": 11, "fontface": "bold"},
        heatmap_legend_param={"at": [0, 0.5, 1]},
    )
    expected_ids = table.index.take(ts.row_order(plot)).tolist()
    metadata = {"dataset": "synthetic window signals", "seed": seed, "units": "a.u."}
    for key, include_data in [("metadata", False), ("with_values", True)]:
        path = ts.export_bundle(
            plot, target / f"15_ts_bundle_{key}.zip", include_data=include_data,
            source_metadata=metadata, overwrite=True,
        )
        manifest = ts.verify_bundle(path)
        assert manifest["integrity_verified"] and manifest["data_included"] is include_data
        panel = manifest["panels"][0]["path"]
        with ZipFile(path) as archive:
            order = json.loads(archive.read(f"{panel}/order.json"))
            assert order["row"]["display_ids"] == expected_ids
            if not include_data:
                for fmt in ("png", "svg", "pdf"):
                    # Use the exact preview from the verified bundle.
                    (target / f"15_ts_bundle__windows.{fmt}").write_bytes(
                        archive.read(f"images/heatmap.{fmt}"),
                    )
        print(f"{path.name}: verified, rows in display order: {', '.join(expected_ids)}")


if __name__ == "__main__":
    output = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("figures")
    output.mkdir(parents=True, exist_ok=True)
    export_example(output)
