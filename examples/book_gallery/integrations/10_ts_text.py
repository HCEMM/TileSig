"""Style native labels and lay out a separately exportable text box."""
from pathlib import Path
import sys

import pandas as pd
import tilesig as ts


def make_figures():
    values = pd.DataFrame(
        [[0.5, 0.6, 0.8, 1.0], [0.7, 0.7, 1.0, 1.1],
         [0.3, 0.5, 0.7, 0.9], [0.4, 0.6, 0.8, 1.0]],
        index=["Unit A", "Unit B", "Unit C", "Unit D"],
        columns=["5 min", "10 min", "15 min", "20 min"],
    )
    ink = "#17354f"
    teal = "#1f6f5f"
    actions = pd.Series(["Reference", "Routine", "Inspect", "Routine"], index=values.index)
    top = ts.HeatmapAnnotation(
        Phase=ts.anno_text(["Start", "Ramp", "Hold", "End"], gp={"fontsize": 9, "col": teal}),
        annotation_height=6,
        annotation_name_gp={"fontsize": 9, "fontface": "bold", "col": ink},
        annotation_name_rot=0,
    )
    notes = ts.rowAnnotation(
        Check=ts.anno_text(
            actions, which="row", location=0.04, just="left",
            gp={"fontsize": 9, "col": [ink, ink, teal, ink],
                "fontface": ["plain", "plain", "bold", "plain"]},
        ),
        annotation_width=29,
        annotation_name_side="top",
        annotation_name_rot=0,
        annotation_name_gp={"fontsize": 9, "fontface": "bold", "col": ink},
    )
    heatmap = ts.Heatmap(
        values,
        name="Signal (µA)",
        col=ts.colorRamp2([0.3, 0.7, 1.1], ["#f7faf9", "#b1d2cb", teal]),
        vmin=0.3,
        vmax=1.1,
        z_score=False,
        row_cluster=False,
        col_cluster=False,
        row_split=["α", "α", "β", "β"],
        row_title=["Bank α", "Bank β"],
        row_title_gp={"fontsize": 10, "fontface": "bold", "col": ink},
        row_title_rot=90,
        row_names_side="left",
        row_names_gp={"fontsize": 9, "fontface": "italic"},
        column_names_rot=0,
        column_names_gp={"fontsize": 9, "fontface": "plain"},
        column_title="Channel checks during a test cycle",
        column_title_gp={"fontsize": 13, "fontface": "bold", "col": ink},
        top_annotation=top,
        right_annotation=notes,
        heatmap_legend_param={
            "at": [0.3, 0.7, 1.1],
            "title_gp": {"fontsize": 10, "fontface": "bold", "col": ink},
            "labels_gp": {"fontsize": 9},
        },
        width=84,
        height=36,
        dpi=240,
    )
    note = ts.TextBox(
        ["Reading the figure", "µA is the current unit.",
         "Inspect flags a manual check before the next test cycle."],
        gp={
            "fontsize": [12, 10, 10],
            "fontface": ["bold", "plain", "italic"],
            "col": [ink, "#212121", teal],
            "fontfamily": "DejaVu Sans",
        },
        background_gp={"fill": "#f3f7fa", "col": "#becbd8", "lwd": 0.6},
        max_width=64,
        padding=8,
        add_new_line=True,
        word_wrap=True,
        round_corners=True,
    )
    return heatmap, note


if __name__ == "__main__":
    output = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("figures")
    output.mkdir(parents=True, exist_ok=True)
    heatmap, note = make_figures()
    for suffix in ("png", "svg", "pdf"):
        heatmap.save(output / f"10_ts_text__labels.{suffix}")
        note.save(output / f"10_ts_text__textbox.{suffix}", dpi=240)
