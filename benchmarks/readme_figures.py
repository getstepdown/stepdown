"""Write the README and docs figures as light and dark SVGs.

Run from the repository root: ``python benchmarks/readme_figures.py``.
Every plotted number is copied from a committed result file named next to it.
The palette passed a categorical check for lightness, chroma, colour-blind
separation and contrast on white and on GitHub's dark surface (#0d1117).
"""

from __future__ import annotations

from html import escape
from pathlib import Path

OUT = Path(__file__).resolve().parents[1] / "docs" / "assets"
FONT = "-apple-system, BlinkMacSystemFont, 'Segoe UI', Helvetica, Arial, sans-serif"

THEMES = {
    "light": {
        "text": "#1f2328",
        "muted": "#59636e",
        "grid": "#d1d9e0",
        "box": "#f6f8fa",
        "stroke": "#d1d9e0",
        "series": ("#2a78d6", "#e0603f"),
        "local": "#ddf4ff",
        "local_stroke": "#2a78d6",
    },
    "dark": {
        "text": "#f0f6fc",
        "muted": "#9198a1",
        "grid": "#3d444d",
        "box": "#151b23",
        "stroke": "#3d444d",
        "series": ("#3987e5", "#ec6d4e"),
        "local": "#0d2744",
        "local_stroke": "#3987e5",
    },
}


def text(x, y, s, size, fill, weight=400, anchor="start"):
    return (
        f'<text x="{x:.1f}" y="{y:.1f}" font-family="{FONT}" font-size="{size}" '
        f'font-weight="{weight}" fill="{fill}" text-anchor="{anchor}">{escape(s)}</text>'
    )


def hbar(x, y, length, thickness, fill, radius=4):
    """A horizontal bar with a 4px rounded data end and a square baseline."""
    radius = min(radius, length / 2, thickness / 2)
    x2 = x + length
    return (
        f'<path d="M{x:.1f},{y:.1f} H{x2 - radius:.1f} Q{x2:.1f},{y:.1f} {x2:.1f},{y + radius:.1f} '
        f"V{y + thickness - radius:.1f} "
        f"Q{x2:.1f},{y + thickness:.1f} {x2 - radius:.1f},{y + thickness:.1f} "
        f'H{x:.1f} Z" fill="{fill}"/>'
    )


def bar_chart(name, title, subtitle, series, groups, note):
    """Horizontal grouped bars on a 0-100% axis. groups: [(label, sublabel, (v1, v2))]."""
    width = 680
    left, right, top = 170, 56, 108
    thick, inner, outer = 18, 4, 26
    group_h = 2 * thick + inner
    height = top + len(groups) * (group_h + outer) + 52
    axis_y = top + len(groups) * (group_h + outer) - outer + 14
    span = width - right - left
    for mode, t in THEMES.items():
        parts = [
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" '
            f'width="{width}" height="{height}" role="img" aria-label="{escape(title)}">',
            f"<title>{escape(title)}. {escape(note)}</title>",
            text(16, 30, title, 20, t["text"], 600),
            text(16, 54, subtitle, 14, t["muted"]),
        ]
        lx = 16
        for (label, _), colour in zip(series, t["series"], strict=True):
            parts.append(f'<rect x="{lx}" y="70" width="12" height="12" rx="3" fill="{colour}"/>')
            parts.append(text(lx + 18, 81, label, 14, t["text"]))
            lx += 34 + 7.4 * len(label)
        for tick in (0, 25, 50, 75, 100):
            x = left + span * tick / 100
            parts.append(
                f'<line x1="{x:.1f}" x2="{x:.1f}" y1="{top - 8}" y2="{axis_y - 8}" '
                f'stroke="{t["grid"]}" stroke-width="1"/>'
            )
            parts.append(text(x, axis_y + 8, f"{tick}%", 12, t["muted"], anchor="middle"))
        for i, (label, sub, values) in enumerate(groups):
            y = top + i * (group_h + outer)
            parts.append(text(16, y + 16, label, 15, t["text"], 600))
            parts.append(text(16, y + 35, sub, 13, t["muted"]))
            for j, (value, colour) in enumerate(zip(values, t["series"], strict=True)):
                by = y + j * (thick + inner)
                length = span * value / 100
                if value > 0:
                    parts.append(hbar(left, by, length, thick, colour))
                shown = "none certified" if value == 0 else f"{value:.1f}%"
                parts.append(text(left + length + 6, by + 14, shown, 13, t["text"], 600))
        parts.append(text(16, height - 14, note, 12, t["muted"]))
        parts.append("</svg>")
        (OUT / f"{name}-{mode}.svg").write_text("\n".join(parts) + "\n", encoding="utf-8")
    bar_chart_narrow(name, title, subtitle, series, groups, note)


def wrap(s, width):
    """Greedy word wrap by character count, for SVG text lines."""
    lines, line = [], ""
    for word in s.split():
        if line and len(line) + 1 + len(word) > width:
            lines.append(line)
            line = word
        else:
            line = f"{line} {word}".strip()
    return lines + ([line] if line else [])


def bar_chart_narrow(name, title, subtitle, series, groups, note):
    """Phone-width variant: group labels above full-width bars."""
    width, left, span = 400, 16, 300
    thick, inner, outer = 16, 4, 22
    head = wrap(title, 34)
    sub = wrap(subtitle, 52)
    foot = wrap(note, 60)
    top = 24 + 24 * len(head) + 18 * len(sub) + 36
    group_h = 22 + 2 * thick + inner
    height = top + len(groups) * (group_h + outer) + 18 + 16 * len(foot)
    for mode, t in THEMES.items():
        parts = [
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" '
            f'width="{width}" height="{height}" role="img" aria-label="{escape(title)}">',
            f"<title>{escape(title)}. {escape(note)}</title>",
        ]
        y = 28
        for line in head:
            parts.append(text(left, y, line, 19, t["text"], 600))
            y += 24
        for line in sub:
            parts.append(text(left, y, line, 13, t["muted"]))
            y += 18
        lx = left
        for (label, _), colour in zip(series, t["series"], strict=True):
            parts.append(
                f'<rect x="{lx}" y="{y + 2}" width="12" height="12" rx="3" fill="{colour}"/>'
            )
            parts.append(text(lx + 18, y + 13, label, 14, t["text"]))
            lx += 34 + 7.4 * len(label)
        for i, (label, sublabel, values) in enumerate(groups):
            gy = top + i * (group_h + outer)
            parts.append(text(left, gy + 14, f"{label} · {sublabel}", 14, t["text"], 600))
            for j, (value, colour) in enumerate(zip(values, t["series"], strict=True)):
                by = gy + 22 + j * (thick + inner)
                length = span * value / 100
                parts.append(
                    f'<rect x="{left}" y="{by}" width="{span}" height="{thick}" rx="4" '
                    f'fill="{t["grid"]}" fill-opacity="0.35"/>'
                )
                if value > 0:
                    parts.append(hbar(left, by, length, thick, colour))
                shown = "none certified" if value == 0 else f"{value:.1f}%"
                parts.append(
                    text(
                        left + max(length, span) + 6 if value > 70 else left + length + 6,
                        by + 13,
                        shown,
                        13,
                        t["text"],
                        600,
                    )
                )
        fy = height - 16 * len(foot) - 6
        for line in foot:
            parts.append(text(left, fy, line, 12, t["muted"]))
            fy += 16
        parts.append("</svg>")
        (OUT / f"{name}-narrow-{mode}.svg").write_text("\n".join(parts) + "\n", encoding="utf-8")


def arrow(x1, y1, x2, y2, colour, width=2):
    """A straight arrow with a small filled head."""
    if x1 == x2:
        sign = 1 if y2 > y1 else -1
        head = f"{x2 - 5},{y2 - 8 * sign} {x2 + 5},{y2 - 8 * sign} {x2},{y2}"
        line_end = (x2, y2 - 7 * sign)
    else:
        head = f"{x2 - 8},{y2 - 5} {x2 - 8},{y2 + 5} {x2},{y2}"
        line_end = (x2 - 7, y2)
    return (
        f'<line x1="{x1}" y1="{y1}" x2="{line_end[0]}" y2="{line_end[1]}" stroke="{colour}" '
        f'stroke-width="{width}" stroke-linecap="round"/><polygon points="{head}" fill="{colour}"/>'
    )


def flow():
    """Hero: how one request flows through the local routes to the LLM."""
    width, height = 760, 300
    stages = [
        ("Exact match", "seen before"),
        ("Phrase rule", "rule + model agree"),
        ("Small model", "confident, familiar"),
    ]
    box_w, box_h, gap, x0, y0 = 150, 76, 40, 18, 64
    title = "How Stepdown handles one request"
    for mode, t in THEMES.items():
        p = [
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" '
            f'width="{width}" height="{height}" role="img" aria-label="{title}">',
            f"<title>{title}: exact match, then phrase rule, then small model; anything "
            "they decline goes to your LLM. Local routes are switched on only if held-out "
            "logs show they fit your error budget.</title>",
            text(x0, 28, "request", 15, t["muted"]),
            arrow(x0 + 30, 38, x0 + 30, y0 - 2, t["muted"]),
        ]
        xs = [x0 + i * (box_w + gap) for i in range(4)]
        for i, (name, sub) in enumerate(stages):
            x = xs[i]
            p.append(
                f'<rect x="{x}" y="{y0}" width="{box_w}" height="{box_h}" rx="10" '
                f'fill="{t["box"]}" stroke="{t["stroke"]}" stroke-width="1.5"/>'
            )
            p.append(text(x + 14, y0 + 30, f"{i + 1}  {name}", 17, t["text"], 600))
            p.append(text(x + 14, y0 + 54, sub, 13, t["muted"]))
            p.append(arrow(x + box_w, y0 + box_h / 2, x + box_w + gap, y0 + box_h / 2, t["muted"]))
            p.append(
                text(x + box_w + gap / 2, y0 + box_h / 2 - 8, "no", 12, t["muted"], anchor="middle")
            )
            p.append(arrow(x + box_w / 2, y0 + box_h, x + box_w / 2, 196, t["series"][0], 2.5))
            p.append(text(x + box_w / 2 + 8, y0 + box_h + 26, "yes", 12, t["muted"]))
        llm_x = xs[3]
        p.append(
            f'<rect x="{llm_x}" y="{y0}" width="{box_w}" height="{box_h}" rx="10" '
            f'fill="{t["box"]}" stroke="{t["series"][1]}" stroke-width="2"/>'
        )
        p.append(text(llm_x + 14, y0 + 30, "Your LLM", 17, t["text"], 600))
        p.append(text(llm_x + 14, y0 + 54, "everything else", 13, t["muted"]))
        lw = xs[2] + box_w - x0
        p.append(
            f'<rect x="{x0}" y="196" width="{lw}" height="56" rx="10" fill="{t["local"]}" '
            f'stroke="{t["local_stroke"]}" stroke-width="1.5"/>'
        )
        p.append(text(x0 + 16, 221, "Answered locally, in milliseconds", 16, t["text"], 600))
        p.append(
            text(
                x0 + 16,
                242,
                "each route is on only if held-out logs show it fits your error budget",
                13,
                t["muted"],
            )
        )
        p.append(text(llm_x + 2, 221, "A sample of local", 13, t["muted"]))
        p.append(text(llm_x + 2, 239, "answers is spot-checked", 13, t["muted"]))
        p.append(text(llm_x + 2, 257, "against the LLM", 13, t["muted"]))
        p.append(
            text(
                x0,
                288,
                "Routes that start to disagree with the LLM are switched off.",
                13,
                t["muted"],
            )
        )
        p.append("</svg>")
        (OUT / f"flow-{mode}.svg").write_text("\n".join(p) + "\n", encoding="utf-8")


def flow_narrow():
    """Phone-width hero: the same flow, stacked vertically."""
    width, height = 400, 470
    stages = [
        ("Exact match", "seen before"),
        ("Phrase rule", "rule + model agree"),
        ("Small model", "confident, familiar"),
    ]
    bx, bw, bh, step, y0 = 16, 196, 62, 92, 40
    rx, rw = 262, 122
    title = "How Stepdown handles one request"
    for mode, t in THEMES.items():
        p = [
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" '
            f'width="{width}" height="{height}" role="img" aria-label="{title}">',
            f"<title>{title}: exact match, then phrase rule, then small model; anything "
            "they decline goes to your LLM.</title>",
            text(bx, 22, "request", 14, t["muted"]),
            arrow(bx + 100, 28, bx + 100, y0 - 1, t["muted"]),
        ]
        ys = [y0 + i * step for i in range(4)]
        for i, (name, sub) in enumerate(stages):
            y = ys[i]
            p.append(
                f'<rect x="{bx}" y="{y}" width="{bw}" height="{bh}" rx="10" '
                f'fill="{t["box"]}" stroke="{t["stroke"]}" stroke-width="1.5"/>'
            )
            p.append(text(bx + 12, y + 26, f"{i + 1}  {name}", 16, t["text"], 600))
            p.append(text(bx + 12, y + 47, sub, 13, t["muted"]))
            p.append(arrow(bx + bw, y + bh / 2, rx, y + bh / 2, t["series"][0], 2.5))
            p.append(text(bx + bw + 10, y + bh / 2 - 7, "yes", 12, t["muted"]))
            p.append(arrow(bx + 100, y + bh, bx + 100, y + step, t["muted"]))
            p.append(text(bx + 108, y + bh + 20, "no", 12, t["muted"]))
        y = ys[3]
        p.append(
            f'<rect x="{bx}" y="{y}" width="{bw}" height="{bh}" rx="10" '
            f'fill="{t["box"]}" stroke="{t["series"][1]}" stroke-width="2"/>'
        )
        p.append(text(bx + 12, y + 26, "Your LLM", 16, t["text"], 600))
        p.append(text(bx + 12, y + 47, "everything else", 13, t["muted"]))
        top, bottom = ys[0], ys[2] + bh
        p.append(
            f'<rect x="{rx}" y="{top}" width="{rw}" height="{bottom - top}" rx="10" '
            f'fill="{t["local"]}" stroke="{t["local_stroke"]}" stroke-width="1.5"/>'
        )
        for k, line in enumerate(["Answered", "locally, in", "milliseconds"]):
            p.append(text(rx + 12, top + 30 + 20 * k, line, 15, t["text"], 600))
        for k, line in enumerate(
            ["each route is on", "only if held-out", "logs show it fits", "your error budget"]
        ):
            p.append(text(rx + 12, top + 112 + 18 * k, line, 12, t["muted"]))
        for k, line in enumerate(
            [
                "A sample of local answers is spot-checked against the",
                "LLM; routes that start to disagree are switched off.",
            ]
        ):
            p.append(text(bx, ys[3] + bh + 34 + 18 * k, line, 13, t["muted"]))
        p.append("</svg>")
        (OUT / f"flow-narrow-{mode}.svg").write_text("\n".join(p) + "\n", encoding="utf-8")


def main():
    flow()
    flow_narrow()
    # results/v0.3.0/banking77 and results/v0.3.0/clinc150. Dataset labels as teacher,
    # BGE embedding tier, mean of 3 seeds.
    bar_chart(
        "chart-coverage",
        "Share of requests answered locally",
        "Dataset labels stand in for the LLM · embedding tier on · mean of 3 seeds",
        [("1% error budget", None), ("3% error budget", None)],
        [("Banking77", "77 intents", (57.9, 60.9)), ("CLINC150", "151 intents", (40.2, 40.2))],
        "Measured disagreement on local answers: 0.90% and 1.21% (Banking77), 0.69% (CLINC150).",
    )
    # results/r2-vs-tracer-main-dc2acf0/novel-class.md, default TRACER profile, mean of 3 seeds.
    # Plotted value = 100% - novel coverage. Stepdown is the same on 0.3.0 (results/v0.3.0).
    bar_chart(
        "chart-unseen",
        "Requests from unseen categories sent back to the LLM",
        "Categories held out of the logs · higher is better: every local answer here is wrong",
        [("Stepdown", None), ("TRACER 0.3.3", None)],
        [
            ("Banking77", "1% budget", (98.96, 91.15)),
            ("Banking77", "3% budget", (98.96, 69.17)),
            ("CLINC150", "1% budget", (98.96, 82.08)),
            ("CLINC150", "3% budget", (98.96, 41.40)),
        ],
        "Mean of 3 seeds, dataset labels as teacher. Compared with TRACER's PyPI release, 0.3.3.",
    )
    # README table vs results/real-teacher/summary.md (gemini-3.5-flash-lite), mean of 3 seeds.
    bar_chart(
        "chart-teacher",
        "Answered locally: dataset labels vs a real LLM",
        "Same harness and splits; the real LLM is Gemini Flash-Lite · mean of 3 seeds",
        [("Dataset labels", None), ("Gemini Flash-Lite", None)],
        [
            ("Banking77", "1% budget", (57.9, 0.0)),
            ("Banking77", "3% budget", (60.9, 18.6)),
            ("CLINC150", "1% budget", (40.2, 18.7)),
            ("CLINC150", "3% budget", (40.2, 27.4)),
        ],
        "The budget held in every cell; Gemini labels near-identical inputs "
        "differently far more often.",
    )


if __name__ == "__main__":
    main()
