"""Compose two different input row orders with an indexed row annotation."""

import argparse
from base64 import b64decode
from io import BytesIO
import json
from pathlib import Path
from xml.etree import ElementTree as ET
from zipfile import ZipFile

import pandas as pd
from PIL import Image
import tilesig as ts


def track_colors(svg, row_count):
    """Sample the center of each row in the only raster image, the annotation strip."""
    root = ET.fromstring(svg)
    images = [node for node in root.iter() if node.tag.endswith("}image")]
    assert len(images) == 1
    uri = images[0].attrib["{http://www.w3.org/1999/xlink}href"]
    assert uri.startswith("data:image/png;base64,")
    with Image.open(BytesIO(b64decode(uri.partition(",")[2]))) as image:
        rgb = image.convert("RGB")
        return [
            "#{:02x}{:02x}{:02x}".format(*rgb.getpixel((rgb.width // 2, int((row + 0.5) * rgb.height / row_count))))
            for row in range(row_count)
        ]


def main(output: Path) -> None:
    output.mkdir(parents=True, exist_ok=True)
    left = pd.DataFrame([[1, 2], [5, 4], [7, 8]], index=["r1", "r2", "r3"], columns=["s1", "s2"])
    right = pd.DataFrame([[3, 4], [5, 8], [3, 9]], index=["r2", "r3", "r1"], columns=["t1", "t2"])
    labels = pd.DataFrame({"State": ["green", "blue", "red"]}, index=["r2", "r1", "r3"])
    palette = {"red": "#cb181d", "blue": "#2171b5", "green": "#238b45"}
    track = ts.rowAnnotation(labels, col={"State": palette}, show_legend=False)
    options = dict(
        ordering=None, cluster_rows=False, cluster_columns=False, z_score=False,
        row_dendrogram="none", column_dendrogram="none", use_raster=False,
        width_mm=32, height_mm=28, dpi=90, show_heatmap_legend=False,
        show_row_names=True, show_column_names=False,
    )
    ordered_ids = ["r3", "r1", "r2"]
    first = ts.Heatmap(left, row_order=ordered_ids, name="Left", **options)
    second = ts.Heatmap(right, name="Right", **options)
    composition = first + track + second

    # Inspect the bundle's actual post-alignment orders and shared visual output.
    path = ts.export_bundle(composition, output / "composition.zip", formats=("svg",), overwrite=True)
    with ZipFile(path) as archive:
        left_order = json.loads(archive.read("panels/0000/order.json"))["row"]
        annotation_order = json.loads(archive.read("panels/0001/order.json"))["row"]
        right_order = json.loads(archive.read("panels/0002/order.json"))["row"]
        svg = archive.read("images/heatmap.svg")
    assert left_order["display_ids"] == annotation_order["display_ids"] == right_order["display_ids"] == ordered_ids
    assert right_order["display_source_positions"] == [1, 2, 0]
    colors = track_colors(svg, row_count=len(ordered_ids))
    assert colors == [palette[state] for state in labels.loc[ordered_ids, "State"]]
    (output / "composition.svg").write_bytes(svg)
    report = {
        "tilesig_version": ts.__version__, "left_source_ids": left_order["source_ids"],
        "right_source_ids": right_order["source_ids"], "display_ids": right_order["display_ids"],
        "right_positions": right_order["display_source_positions"], "rendered_annotation_colors": colors,
    }
    (output / "report.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output_dir", type=Path)
    main(parser.parse_args().output_dir)
