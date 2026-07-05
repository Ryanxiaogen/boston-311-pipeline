"""Render the three portfolio charts from analyze.py's report CSVs.

Style follows a single-hue-per-chart, minimal-chrome convention: thin bars,
hairline gridlines, direct labels used sparingly, no dual axes.
"""
import sys
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from config import CHARTS_DIR, DATA_PROCESSED_DIR

BLUE = "#2a78d6"
INK_PRIMARY = "#0b0b0b"
INK_SECONDARY = "#52514e"
INK_MUTED = "#898781"
GRIDLINE = "#e1e0d9"
BASELINE = "#c3c2b7"
SURFACE = "#fcfcfb"

plt.rcParams.update({
    "font.family": "sans-serif",
    "font.sans-serif": ["Segoe UI", "DejaVu Sans", "Arial"],
    "figure.facecolor": SURFACE,
    "axes.facecolor": SURFACE,
    "axes.edgecolor": BASELINE,
    "text.color": INK_PRIMARY,
    "axes.labelcolor": INK_SECONDARY,
    "xtick.color": INK_MUTED,
    "ytick.color": INK_MUTED,
})


def style_axes(ax, hide_x_spine=False):
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_visible(False)
    if hide_x_spine:
        ax.spines["bottom"].set_visible(False)
    else:
        ax.spines["bottom"].set_color(BASELINE)


def chart_department_response_time():
    df = pd.read_csv(DATA_PROCESSED_DIR / "report_department_summary.csv")
    # Descending so the fastest department ends up at the top of the
    # horizontal bar chart (barh plots row 0 at the bottom).
    df = df.sort_values("avg_response_days", ascending=False)

    fig, ax = plt.subplots(figsize=(9, 5.5), dpi=150)
    bars = ax.barh(df["department_name"], df["avg_response_days"], color=BLUE, height=0.6)
    ax.xaxis.grid(True, color=GRIDLINE, linewidth=1)
    ax.set_axisbelow(True)
    style_axes(ax)
    ax.set_xlabel("Average days to close (closed cases only)")
    ax.set_title(
        "Which departments close 311 requests fastest?",
        fontsize=13, fontweight="bold", color=INK_PRIMARY, loc="left", pad=14,
    )
    ax.tick_params(axis="y", length=0)

    for bar, value in zip(bars, df["avg_response_days"]):
        ax.text(
            bar.get_width() + df["avg_response_days"].max() * 0.015,
            bar.get_y() + bar.get_height() / 2,
            f"{value:g}d",
            va="center", ha="left", color=INK_SECONDARY, fontsize=9,
        )

    fig.tight_layout()
    fig.savefig(CHARTS_DIR / "dept_avg_response_time.png")
    plt.close(fig)


def chart_neighborhood_comparison():
    df = pd.read_csv(DATA_PROCESSED_DIR / "report_neighborhood_summary.csv")
    # Descending so the fastest neighborhood ends up at the top of the
    # horizontal bar chart (barh plots row 0 at the bottom).
    df = df.sort_values("avg_response_hours", ascending=False)
    df["avg_response_days"] = df["avg_response_hours"] / 24.0

    fig, ax = plt.subplots(figsize=(9, 8), dpi=150)
    bars = ax.barh(df["neighborhood"], df["avg_response_days"], color=BLUE, height=0.65)
    ax.xaxis.grid(True, color=GRIDLINE, linewidth=1)
    ax.set_axisbelow(True)
    style_axes(ax)
    ax.set_xlabel("Average days to close (closed cases only)")
    ax.set_title(
        "Response time by neighborhood, fastest to slowest",
        fontsize=13, fontweight="bold", color=INK_PRIMARY, loc="left", pad=14,
    )
    ax.tick_params(axis="y", length=0, labelsize=8.5)

    # Label only the fastest and slowest to keep the chart readable at
    # this many categories - every-bar labels would be noise here.
    fastest_idx, slowest_idx = 0, len(df) - 1
    for i in (fastest_idx, slowest_idx):
        bar = bars[i]
        ax.text(
            bar.get_width() + df["avg_response_days"].max() * 0.012,
            bar.get_y() + bar.get_height() / 2,
            f"{df['avg_response_days'].iloc[i]:.1f}d",
            va="center", ha="left", color=INK_SECONDARY, fontsize=9, fontweight="bold",
        )

    fig.tight_layout()
    fig.savefig(CHARTS_DIR / "neighborhood_comparison.png")
    plt.close(fig)


def chart_monthly_trend():
    df = pd.read_csv(DATA_PROCESSED_DIR / "report_monthly_trend.csv", parse_dates=["open_month"])
    df = df.sort_values("open_month")
    df["avg_response_days"] = df["avg_response_hours"] / 24.0

    fig, ax = plt.subplots(figsize=(10, 5.5), dpi=150)
    ax.plot(
        df["open_month"], df["avg_response_days"],
        color=BLUE, linewidth=2, solid_capstyle="round", marker="o", markersize=4,
        markerfacecolor=BLUE, markeredgecolor=SURFACE, markeredgewidth=1,
    )
    ax.yaxis.grid(True, color=GRIDLINE, linewidth=1)
    ax.set_axisbelow(True)
    style_axes(ax)
    ax.set_ylabel("Average days to close")
    ax.set_title(
        "Citywide monthly response time, 2023-2024",
        fontsize=13, fontweight="bold", color=INK_PRIMARY, loc="left", pad=14,
    )

    last_value = df["avg_response_days"].iloc[-1]
    ax.annotate(
        f"{last_value:.1f}d",
        xy=(df["open_month"].iloc[-1], last_value),
        xytext=(8, 0), textcoords="offset points",
        va="center", color=INK_SECONDARY, fontsize=9, fontweight="bold",
    )

    # Recent months look artificially "fast": long-running cases opened
    # near the end of the window haven't all closed yet, and those that
    # stall never enter this closed-cases-only average.
    fig.text(
        0.01, -0.02,
        "Note: averages include only closed cases. Recent months skew faster because "
        "slow or stalled cases from those cohorts haven't closed (and aren't counted) yet.",
        fontsize=8, color=INK_MUTED, ha="left",
    )

    fig.tight_layout()
    fig.savefig(CHARTS_DIR / "monthly_trend.png", bbox_inches="tight")
    plt.close(fig)


def main():
    CHARTS_DIR.mkdir(parents=True, exist_ok=True)
    chart_department_response_time()
    chart_neighborhood_comparison()
    chart_monthly_trend()
    print(f"[done] charts written to {CHARTS_DIR}")


if __name__ == "__main__":
    main()
