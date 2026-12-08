"""Render a linear Set1 overview of verified real-data ordering measurements."""

import csv
import html
from pathlib import Path
import shutil

from ordered_real_data import DATASETS, FORMATS, LOADED_RESULTS, read_loaded_comparison


LABELS = {
    "rna_genescore": "RNA and reference-aligned GeneScore",
    "tcga": "TCGA expression",
    "capper": "Capper methylation",
    "fetal_full_population": "Fetal lung full populations",
    "nsclc_multiome": "Lung samples",
}
STEM = "real_data_ordering"


def build():
    import matplotlib.pyplot as plt

    if set(LABELS) != set(DATASETS):
        raise ValueError("The benchmark chart must label each real-data example")
    records = {}
    for slug in LABELS:
        rows = read_loaded_comparison(LOADED_RESULTS / slug)["runs"]
        records[slug] = {r["mode"]: r for r in rows}

    with (LOADED_RESULTS / f"{STEM}.csv").open("w", encoding="utf-8", newline="") as stream:
        keys = ["dataset", "mode", "order_s", "block_mean_s", "png_s", "loaded_to_png_s",
                "sampled_tree_rss_measured_mib", "sampled_tree_rss_lifetime_mib", "input_load_s", "loaded_input_bytes"]
        writer = csv.DictWriter(stream, fieldnames=keys, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(r for modes in records.values() for r in modes.values())

    with plt.rc_context({"axes.spines.top": False, "axes.spines.right": False, "svg.fonttype": "none",
                         "font.family": "Arial", "pdf.fonttype": 42}):
        fig, axes = plt.subplots(1, 2, sharey=True, figsize=(11.4, 4.4))
        fig.subplots_adjust(left=.34, right=.97, bottom=.28, top=.78, wspace=.28)
        fig.text(.34, .92, "TileSig ordering on five real-data examples", fontsize=16, weight="bold")
        fig.text(.34, .865, "Saved split order and default automatic order use the same block sizes",
                 fontsize=9.5, color="#4a4a4a")
        modes = (("frozen", "Saved order", "#e41a1c", "o", -.11),
                 ("auto", "Default automatic order", "#377eb8", "s", .11))
        ticks = list(range(len(records)))
        for ax, (key, xlabel, divisor) in zip(axes, (
            ("loaded_to_png_s", "From loaded data to PNG (s)", 1),
            ("sampled_tree_rss_measured_mib", "Sampled peak RSS (GiB)", 1024),
        )):
            for mode, label, color, marker, offset in modes:
                scores = [runs[mode][key] / divisor for runs in records.values()]
                ax.scatter(scores, [i + offset for i in ticks], s=27, color=color,
                           marker=marker, label=label, zorder=3)
            ax.set_xlim(left=0)
            ax.set_ylim(len(records) - .58, -.42)
            ax.set_xlabel(xlabel)
            ax.set_xscale("linear")
            ax.grid(axis="x", color="#e4e7e5", linewidth=.7)
            ax.set_axisbelow(True)
        axes[0].set_yticks(ticks, [LABELS[slug] for slug in records])
        handles, labels = axes[0].get_legend_handles_labels()
        fig.legend(handles, labels, loc="lower left", bbox_to_anchor=(.330, .080), ncol=2, frameon=False)
        fig.text(.34, .045, "One CPU run per setting. Peak RSS covers the loaded-data to PNG interval.",
                 fontsize=8.5, color="#4a4a4a")
        for fmt in FORMATS:
            fig.savefig(LOADED_RESULTS / f"{STEM}.{fmt}", dpi=220, facecolor="white")
        plt.close(fig)


def publish_summary(out):
    files = [LOADED_RESULTS / f"{STEM}.{extension}" for extension in (*FORMATS, "csv")]
    if not all(path.is_file() for path in files):
        return ""
    directory = Path(out) / "benchmark"
    directory.mkdir(exist_ok=True)
    for path in files:
        shutil.copyfile(path, directory / path.name)
    links = " · ".join(f'<a href="benchmark/{STEM}.{ext}">{html.escape(ext.upper())}</a>'
                       for ext in ("svg", "pdf", "csv"))
    return (f'<h3>Real-data ordering benchmark</h3><figure>'
            f'<img src="benchmark/{STEM}.png" alt="TileSig time and memory for five real-data examples" '
            f'loading="lazy"><figcaption>Saved order and default automatic order measured from loaded data to PNG. '
            f'For the full fetal lung populations, both modes use the RNA order for shared cell families. '
            f'{links}</figcaption></figure>')


if __name__ == "__main__":
    build()
