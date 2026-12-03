"""Transparent benchmark figures and offline regeneration from aggregate CSVs."""

import argparse
import csv
import json
import math
import os
import statistics
import tempfile
from collections import defaultdict
from pathlib import Path

os.environ.setdefault("MPLCONFIGDIR", str(Path(tempfile.gettempdir()) / "stepdown-matplotlib"))
os.environ.setdefault("XDG_CACHE_HOME", str(Path(tempfile.gettempdir()) / "stepdown-cache"))
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from cycler import cycler
from matplotlib.ticker import FuncFormatter, MaxNLocator, PercentFormatter

THEMES = {
    "light": ("#24292f", "#57606a", "#d0d7de", ["#0072b2", "#b34b00", "#007b65", "#954b91"]),
    "dark": ("#e6edf3", "#b1bac4", "#484f58", ["#56b4e9", "#ffa657", "#4dd4b0", "#d2a8ff"]),
}
SCENARIOS = {
    "iid": "Official test split",
    "unseen-class": "Unseen classes",
    "subset-to-full": "Subset to full catalog",
    "clinc-oos": "Out of scope",
}
METHODS = {
    "stepdown": "Stepdown",
    "teacher-only": "Teacher only",
    "small-model": "Small model",
    "naive-0.9": "Confidence ≥90%",
    "semantic-cache": "Semantic cache",
}
PLOTS = ("coverage-vs-size", "coverage-vs-epsilon", "savings-vs-error")


def style(theme):
    foreground, muted, grid, palette = THEMES[theme]
    return {
        "font.family": "DejaVu Sans",
        "font.size": 11,
        "text.color": foreground,
        "axes.labelcolor": foreground,
        "axes.edgecolor": grid,
        "axes.titleweight": "bold",
        "axes.titlesize": 12,
        "xtick.color": muted,
        "ytick.color": muted,
        "grid.color": grid,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.prop_cycle": cycler(color=palette),
        "lines.linewidth": 2,
        "lines.markersize": 5,
        "legend.fontsize": 11,
        "legend.frameon": False,
        "svg.fonttype": "none",
        "svg.hashsalt": "stepdown-benchmarks",
        "savefig.transparent": True,
    }


def title(metadata):
    dataset = {"banking77": "Banking77", "clinc150": "CLINC150"}.get(
        metadata["dataset"], metadata["dataset"].replace("_", " ").title()
    )
    return f"{dataset} · Stepdown"


def footer(metadata):
    if metadata.get("teacher_kind") == "local-open-weights":
        return "DEV ONLY · local teacher: " + metadata["teacher"].split("/")[-1]
    return "DEV ONLY · label-as-teacher · API $0"


def coverage_figure(rows, metadata, xkey):
    rows = [r for r in rows if r["method"] == "stepdown"]
    order = list(SCENARIOS)
    scenarios = sorted(
        {r["scenario"] for r in rows}, key=lambda s: order.index(s) if s in order else len(order)
    )
    columns = min(2, len(scenarios)) or 1
    nrows = max(1, math.ceil(len(scenarios) / columns))
    fig, axes = plt.subplots(nrows, columns, figsize=(9, 3 * nrows + 1.5), squeeze=False)
    handles, labels = [], []
    for ax, scenario in zip(axes.flat, scenarios):
        groups = defaultdict(list)
        for row in rows:
            if row["scenario"] == scenario:
                groups[(row["epsilon"], row["size"])].append(row["coverage"])
        curves = defaultdict(list)
        for (epsilon, size), values in groups.items():
            curves[epsilon if xkey == "size" else size].append(
                (
                    size if xkey == "size" else epsilon,
                    statistics.mean(values),
                    statistics.stdev(values) if len(values) > 1 else 0,
                )
            )
        for index, (setting, points) in enumerate(sorted(curves.items())):
            points.sort()
            x, y, error = zip(*points)
            label = f"{setting:.0%}" if xkey == "size" else f"{setting:,} logs"
            line = ax.errorbar(
                x, y, yerr=error, capsize=3, marker=("o", "s", "^", "D")[index % 4], label=label
            )
            if label not in labels:
                handles.append(line)
                labels.append(label)
        ax.set(
            title=SCENARIOS.get(scenario, scenario.replace("-", " ").title()),
            xlabel="Logged calls" if xkey == "size" else "Target accepted error",
            ylabel="Requests answered locally",
            ylim=(-0.02, 1.04),
        )
        ax.yaxis.set_major_formatter(PercentFormatter(1))
        ax.set_yticks([0, 0.25, 0.5, 0.75, 1])
        if xkey == "size":
            ax.xaxis.set_major_formatter(
                FuncFormatter(
                    lambda x, _: (
                        f"{x / 1000:.1f}".rstrip("0").rstrip(".") + "k" if x >= 1000 else f"{x:g}"
                    )
                )
            )
            # Full-pool sizes can differ slightly across seeds; don't overlap tick labels.
            ax.xaxis.set_major_locator(MaxNLocator(nbins=4, min_n_ticks=3))
        else:
            ax.xaxis.set_major_formatter(PercentFormatter(1))
            ticks = sorted({r[xkey] for r in rows if r["scenario"] == scenario})
            if len(ticks) <= 5:
                ax.set_xticks(ticks)
        ax.grid(axis="y", linewidth=0.7, alpha=0.65)
        ax.set_axisbelow(True)
    for ax in list(axes.flat)[len(scenarios) :]:
        ax.set_visible(False)
    fig.suptitle(title(metadata), fontsize=16, fontweight="bold", y=0.98)
    fig.legend(
        handles,
        labels,
        title="Target accepted error" if xkey == "size" else "Training log",
        loc="lower center",
        bbox_to_anchor=(0.5, 0.04),
        ncol=min(4, len(labels)) or 1,
    )
    fig.text(0.5, 0.015, footer(metadata) + " · mean ± seed SD", ha="center", fontsize=10)
    fig.tight_layout(rect=(0, 0.15, 1, 0.94), h_pad=2, w_pad=2)
    return fig


def savings_figure(rows, metadata):
    fig, ax = plt.subplots(figsize=(9, 5.4))
    local = metadata.get("teacher_kind") == "local-open-weights"
    saving_key = "teacher_calls_avoided_fraction" if local else "modeled_savings"
    for index, method in enumerate(sorted({r["method"] for r in rows})):
        points = [r for r in rows if r["method"] == method and r.get(saving_key) is not None]
        ax.scatter(
            [r["added_error_truth"] for r in points],
            [r[saving_key] for r in points],
            label=METHODS.get(method, method.replace("-", " ").title()),
            marker=("o", "s", "^", "D", "X")[index % 5],
            s=32,
            alpha=0.8,
        )
    ax.set(
        xlabel="Added error vs. ground truth",
        ylabel="Local teacher calls avoided" if local else "Modeled savings, including shadow",
    )
    ax.xaxis.set_major_formatter(PercentFormatter(1))
    ax.yaxis.set_major_formatter(PercentFormatter(1))
    ax.grid(linewidth=0.7, alpha=0.65)
    ax.set_axisbelow(True)
    fig.suptitle(title(metadata) + " · all scenarios", fontsize=16, fontweight="bold")
    fig.legend(
        *ax.get_legend_handles_labels(), loc="lower center", bbox_to_anchor=(0.5, 0.05), ncol=3
    )
    fig.text(0.5, 0.015, footer(metadata), ha="center", fontsize=10)
    fig.tight_layout(rect=(0, 0.2, 1, 0.94))
    return fig


def write_plots(rows, directory, metadata, plots=PLOTS):
    """Render only: never refit models, rewrite metrics or contact a teacher."""
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    provenance = {
        "Description": json.dumps(metadata.get("hardware", {}), sort_keys=True)
        + " providers="
        + str(metadata.get("onnxruntime_providers", []))
    }
    for name in plots:
        for theme in THEMES:
            with plt.rc_context(style(theme)):
                fig = (
                    savings_figure(rows, metadata)
                    if name == "savings-vs-error"
                    else coverage_figure(
                        rows, metadata, "size" if name == "coverage-vs-size" else "epsilon"
                    )
                )
                svg = directory / f"{name}-{theme}.svg"
                fig.savefig(svg, transparent=True, metadata={**provenance, "Date": None})
                svg.write_text(
                    "\n".join(line.rstrip() for line in svg.read_text().splitlines()) + "\n"
                )
                if theme == "light":
                    # Existing report links keep working; explicit variants are for <picture>.
                    (directory / f"{name}.svg").write_bytes(svg.read_bytes())
                    fig.savefig(
                        directory / f"{name}.png", transparent=True, dpi=160, metadata=provenance
                    )
                plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directories", type=Path, nargs="+")
    parser.add_argument("--plots", choices=PLOTS, nargs="+", default=PLOTS)
    args = parser.parse_args()
    for directory in args.directories:
        rows = list(csv.DictReader((directory / "summary.csv").open()))
        for row in rows:
            for key in (
                "size",
                "epsilon",
                "coverage",
                "added_error_truth",
                "modeled_savings",
                "teacher_calls_avoided_fraction",
            ):
                if key in row:
                    row[key] = float(row[key]) if row[key] else None
            row["size"] = int(row["size"])
        metadata = json.loads((directory / "metadata.json").read_text())
        if metadata.get("scored") is False or metadata["dataset"] == "goemotions":
            parser.error("Unsupported/unscored studies must not become scored plots")
        write_plots(rows, directory, metadata, args.plots)


if __name__ == "__main__":
    main()
