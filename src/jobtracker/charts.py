"""Reel-friendly charts: every chart is rendered landscape (16:9) and vertical (9:16)."""
from __future__ import annotations

import textwrap
from pathlib import Path
from typing import Any

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

# Validated reference palette (dataviz skill): slots 1-2 pass all-pairs CVD checks.
SURFACE = "#fcfcfb"
INK = "#0b0b0b"
INK_2 = "#52514e"
GRID = "#e4e3df"
BLUE = "#2a78d6"     # series 1 / single-series default
ORANGE = "#eb6834"   # series 2 (India in India-vs-US)
MUTED = "#c9c8c2"    # de-emphasised bars

FORMATS = {
    # name: (width_in, height_in, dpi, base_font, top_safe, bottom_safe)
    "landscape": (16, 9, 100, 17, 0.80, 0.10),
    "vertical": (10.8, 19.2, 100, 26, 0.74, 0.20),  # leaves room for Instagram UI top/bottom
}
HANDLE = "@satyaexplains"


def _style(ax: Any, base: int) -> None:
    ax.set_facecolor(SURFACE)
    for side in ("top", "right", "bottom"):
        ax.spines[side].set_visible(False)
    ax.spines["left"].set_color(GRID)
    ax.tick_params(axis="y", length=0, labelsize=base, labelcolor=INK)
    ax.tick_params(axis="x", length=0, labelsize=base * 0.75, labelcolor=INK_2)
    ax.xaxis.grid(True, color=GRID, linewidth=1)
    ax.set_axisbelow(True)


def _frame(fmt: str, title: str, subtitle: str, footer: str) -> tuple[Any, Any, int]:
    w, h, dpi, base, top, bottom = FORMATS[fmt]
    fig = plt.figure(figsize=(w, h), dpi=dpi, facecolor=SURFACE)
    wrap = 30 if fmt == "vertical" else 70
    fig.text(0.06, 0.965 if fmt == "landscape" else 0.90, "\n".join(textwrap.wrap(title, wrap)),
             fontsize=base * 1.65, fontweight="bold", color=INK, va="top", ha="left")
    n_title_lines = len(textwrap.wrap(title, wrap))
    line_h = base * 1.65 * 1.35 / (h * 72)  # title line height as a fraction of figure height
    sub_y = (0.965 if fmt == "landscape" else 0.90) - n_title_lines * line_h - 0.012
    fig.text(0.06, sub_y, "\n".join(textwrap.wrap(subtitle, wrap + 12)), fontsize=base * 0.85, color=INK_2,
             va="top", ha="left")
    fig.text(0.06, 0.03 if fmt == "landscape" else bottom - 0.05, "\n".join(textwrap.wrap(footer, wrap + 30)),
             fontsize=base * 0.6, color=INK_2, va="bottom", ha="left")
    fig.text(0.94, 0.03 if fmt == "landscape" else bottom - 0.05, HANDLE, fontsize=base * 0.8, color=INK,
             fontweight="bold", va="bottom", ha="right")
    left = 0.30 if fmt == "landscape" else 0.36
    ax = fig.add_axes((left, bottom + 0.04, 0.94 - left - 0.04, sub_y - bottom - 0.12))
    return fig, ax, base


def hbar(items: list[tuple[str, float]], title: str, subtitle: str, footer: str, out_base: Path,
         value_fmt: str = "{:,.0f}", highlight: set[str] | None = None) -> list[Path]:
    """Ranked horizontal bars, biggest on top, value labels at bar ends."""
    paths = []
    items = [(k, v) for k, v in items if v is not None][:12]
    for fmt in FORMATS:
        fig, ax, base = _frame(fmt, title, subtitle, footer)
        if items:
            labels = [k for k, _ in items][::-1]
            vals = [v for _, v in items][::-1]
            colors = [BLUE if (highlight is None or k in highlight) else MUTED for k in labels]
            bars = ax.barh(labels, vals, color=colors, height=0.68, edgecolor=SURFACE, linewidth=2)
            vmax = max(vals) or 1
            for b, v in zip(bars, vals):
                ax.text(b.get_width() + vmax * 0.015, b.get_y() + b.get_height() / 2, value_fmt.format(v),
                        va="center", ha="left", fontsize=base * 0.85, color=INK)
            ax.set_xlim(0, vmax * 1.18)
        _style(ax, base)
        ax.set_xticklabels([])
        ax.xaxis.grid(False)
        p = out_base.parent / f"{out_base.name}_{fmt}.png"
        fig.savefig(p, facecolor=SURFACE)
        plt.close(fig)
        paths.append(p)
    return paths


def paired_hbar(metrics: list[tuple[str, float, float]], names: tuple[str, str], title: str, subtitle: str,
                footer: str, out_base: Path, value_fmt: str = "{:.0f}%") -> list[Path]:
    """Two series per metric (e.g. India vs US), same unit, one axis."""
    paths = []
    for fmt in FORMATS:
        fig, ax, base = _frame(fmt, title, subtitle, footer)
        n = len(metrics)
        h = 0.36
        ys = list(range(n))[::-1]
        vmax = max(max(a, b) for _, a, b in metrics) or 1
        for i, (label, a, b) in enumerate(metrics):
            y = ys[i]
            for off, val, col in ((h / 2 + 0.02, a, ORANGE), (-h / 2 - 0.02, b, BLUE)):
                ax.barh(y + off, val, height=h, color=col, edgecolor=SURFACE, linewidth=2)
                ax.text(val + vmax * 0.015, y + off, value_fmt.format(val), va="center", ha="left",
                        fontsize=base * 0.8, color=INK)
        ax.set_yticks(ys)
        ax.set_yticklabels(["\n".join(textwrap.wrap(m[0], 18 if fmt == "vertical" else 24)) for m in metrics])
        ax.set_xlim(0, vmax * 1.2)
        _style(ax, base)
        ax.set_xticklabels([])
        ax.xaxis.grid(False)
        from matplotlib.patches import Patch
        ax.legend(handles=[Patch(color=ORANGE, label=names[0]), Patch(color=BLUE, label=names[1])],
                  loc="lower right", frameon=False, fontsize=base * 0.85, labelcolor=INK)
        p = out_base.parent / f"{out_base.name}_{fmt}.png"
        fig.savefig(p, facecolor=SURFACE)
        plt.close(fig)
        paths.append(p)
    return paths


def build_charts(summary: dict[str, Any], out_dir: Path) -> list[Path]:
    out_dir.mkdir(parents=True, exist_ok=True)
    o = summary["overall"]
    cov = summary["coverage"]
    month = summary["month"]
    footer = (f"Source: official public career APIs of {cov['companies_ok']} companies, snapshot "
              f"{summary['snapshot_date']}. Rule-based classification; see repo methodology.")
    made: list[Path] = []

    made += hbar([(r["name"], r["count"]) for r in summary["top_ai_hirers"]],
                 "Who is hiring the most AI/ML engineers?",
                 f"Open AI/ML roles by company, {month}. {o['ai_ml_jobs']:,} AI/ML roles out of {o['tech_jobs']:,} tech roles.",
                 footer, out_dir / "top_ai_hirers")

    made += hbar([(r["name"], r["count"]) for r in summary["top_skills_ai"][:12]],
                 "Skills most asked for in AI/ML job posts",
                 f"Number of AI/ML postings mentioning each skill, {month}.",
                 footer, out_dir / "top_skills_ai")

    made += hbar([(r["name"], r["count"]) for r in summary["role_families_tech"][:12]],
                 "What kind of tech roles are open?",
                 f"Open tech roles by role family, {month}.", footer, out_dir / "role_families")

    sen = summary["seniority_tech"]
    total_tech = sum(sen.values()) or 1
    made += hbar([(k, 100 * v / total_tech) for k, v in sen.items()],
                 "How senior are tech openings?",
                 f"Share of open tech roles by seniority, {month}. Blue bars = levels open to freshers and juniors.",
                 footer, out_dir / "seniority", value_fmt="{:.0f}%", highlight={"intern", "fresher", "junior"})

    ind, us = summary["india_vs_us"]["India"], summary["india_vs_us"]["United States"]
    made += paired_hbar(
        [("AI/ML share of tech roles", ind["pct_ai_of_tech"], us["pct_ai_of_tech"]),
         ("Fresher-friendly share of tech roles", ind["pct_fresher_friendly_tech"], us["pct_fresher_friendly_tech"]),
         ("Tech share of all roles", ind["pct_tech_of_all"], us["pct_tech_of_all"]),
         ("Salary published", ind["pct_salary_published"], us["pct_salary_published"])],
        ("India", "United States"), "India vs US: what do the openings look like?",
        f"India: {ind['jobs']:,} roles ({ind['tech_jobs']:,} tech). US: {us['jobs']:,} roles ({us['tech_jobs']:,} tech). {month}.",
        footer, out_dir / "india_vs_us")

    made += hbar([(r["name"], r["count"]) for r in summary["top_india_tech_hirers"]],
                 "Top tech hirers in India right now",
                 f"Open tech roles located in India, {month}.", footer, out_dir / "top_india_tech_hirers")
    return made
