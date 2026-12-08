"""Read overlapping events next to measured latency for the same services."""
from pathlib import Path
import sys

import pandas as pd
import tilesig as ts


def make_figure():
    services = ["Gateway", "Search", "Index", "Cache", "Queue", "Ledger"]
    runs = [f"R{i:02d}" for i in range(1, 13)]
    events = pd.DataFrame(
        [["", "Retry", "", "Retry;Timeout", "Timeout", "", "", "Fallback", "", "", "Retry", ""],
         ["Retry", "", "Retry;Fallback", "Timeout", "", "", "Retry", "", "Timeout;Fallback", "", "", ""],
         ["", "", "", "Fallback", "", "Timeout", "", "", "", "", "Fallback", ""],
         ["", "", "", "", "", "", "", "", "", "Retry", "", ""],
         ["Timeout", "Retry", "", "Timeout;Retry;Fallback", "", "Retry", "Fallback", "", "", "Retry", "", ""],
         ["", "", "Retry", "", "", "", "", "", "Timeout", "", "", "Fallback"]],
        index=services, columns=runs,
    )
    phase = pd.Series(["Pilot"] * 6 + ["Ramp"] * 6, index=runs)
    colors = {"Retry": "#356e99", "Timeout": "#bb7f36", "Fallback": "#2c7769"}

    def frame(sink, x, y, w, h):
        return ts.DrawingContext(sink, x - w / 2, y - h / 2, w, h)

    # Fixed relative slots preserve every event, including a three-event cell.
    graphics = {
        "background": lambda f, x, y, w, h: frame(f, x, y, w, h).rect(.025, .035, .95, .93, fill="#edf2f5"),
        "Retry": lambda f, x, y, w, h: frame(f, x, y, w, h).rect(.10, .12, .80, .22, fill=colors["Retry"]),
        "Timeout": lambda f, x, y, w, h: frame(f, x, y, w, h).rect(.10, .66, .80, .22, fill=colors["Timeout"]),
        "Fallback": lambda f, x, y, w, h: frame(f, x, y, w, h).circle(radius=.13, fill=colors["Fallback"]),
    }
    latency = pd.DataFrame(
        [[168, 145], [219, 201], [138, 149], [79, 76], [254, 231], [175, 183]],
        index=services, columns=["Pilot", "Ramp"],
    )
    common = dict(
        z_score=False, row_cluster=False, col_cluster=False, use_gpu=False,
        dpi=240, height=50, row_names_side="left", row_names_gp={"fontsize": 9},
        column_names_gp={"fontsize": 8.5}, column_names_rot=0,
        column_title_gp={"fontsize": 10, "fontface": "bold"},
    )
    event_panel = ts.oncoPrint(
        events, name="Service events", col=colors, alter_fun=graphics,
        column_split=phase, column_title=["Pilot", "Ramp"], column_gap_mm=3,
        cmap=["white", "white"], show_colnames=True, show_pct=False, right_annotation=[],
        annotation_legend_param={"Alterations": {"title": "Event type"}},
        width=107, **common,
    )
    duration = ts.pheatmap(
        latency, name="Latency (ms)", main="Median latency",
        color=ts.colorRamp2([60, 160, 260], ["#f5f9fb", "#afc5dc", "#6d95ba"]),
        vmin=60, vmax=260, legend_breaks=[60, 160, 260],
        display_numbers=True, number_format="%.0f", fontsize_number=9, number_color="#17354f",
        show_rownames=False, width=36, **common,
    )
    return ts.HeatmapList(
        event_panel, duration, gap_mm=5,
        column_title="Service events and latency by rollout stage",
        column_title_gp={"fontsize": 13, "fontface": "bold", "col": "#17354f"}, padding_mm=2,
    )


if __name__ == "__main__":
    target = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("figures")
    target.mkdir(parents=True, exist_ok=True)
    figure = make_figure()
    for fmt in ("png", "svg", "pdf"):
        figure.save(target / f"14_ts_events__rollout.{fmt}")
