"""Write ranked data tables, audit metrics, and a static research dashboard."""

from dataclasses import asdict
import json
from pathlib import Path
from textwrap import fill

from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.figure import Figure
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.ticker import FuncFormatter, PercentFormatter
import pandas as pd

from .pipeline import ScreenResult


INK = "#172B3A"
MUTED = "#4F6677"
ACCENT = "#137E74"
SECONDARY = "#9AB2BF"
PAPER = "#F4F8F8"


def make_dashboard(result: ScreenResult) -> Figure:
    fig = Figure(figsize=(13.5, 9), facecolor=PAPER)
    FigureCanvasAgg(fig)
    fig.subplots_adjust(left=0.13, right=0.96, top=0.80, bottom=0.12, hspace=0.65, wspace=0.57)
    axes = fig.subplots(2, 2)
    fig.text(0.06, 0.934, "Venture market screen", size=29, color=INK, weight="bold")
    config = result.config
    mandate = f"${config.min_round_usd / 1e6:g}M to ${config.max_round_usd / 1e6:g}M per round"
    selected = result.selected_funding_type.replace("_", " ").title()
    eligible_count = result.quality["eligible_rounds"]
    fig.text(
        0.061, 0.887, f"{selected} selected   |   {mandate}   |   {eligible_count:,} eligible rounds",
        size=13, color=MUTED, parse_math=False,
    )
    fig.text(
        0.06, 0.029, "Teal bars mark selected results. The sector grid shows each market's top three sectors.",
        size=10, color=MUTED,
    )

    for ax in axes.flat:
        ax.set_facecolor(PAPER)
        for spine in ax.spines.values():
            spine.set_visible(False)
        ax.tick_params(axis="both", length=0, pad=6, labelcolor=MUTED)
        ax.set_axisbelow(True)

    funding = result.funding_types.sort_values("mean_raised_usd")
    type_labels = funding["funding_round_type"].str.replace("_", " ").str.title()
    type_colors = [ACCENT if flag else SECONDARY for flag in funding["selected"]]
    share_ax, mean_ax = axes[0]
    share_ax.barh(type_labels, funding["share_of_disclosed_capital"], color=type_colors, height=0.58)
    share_ax.xaxis.set_major_formatter(PercentFormatter(xmax=1, decimals=0))
    share_ax.set_title("Share of all disclosed capital", loc="left", color=INK, weight="bold", pad=12)
    mean_ax.axvspan(config.min_round_usd / 1e6, config.max_round_usd / 1e6, color=ACCENT, alpha=0.13)
    mean_ax.barh(type_labels, funding["mean_raised_usd"] / 1e6, color=type_colors, height=0.58)
    mean_ax.set_title("Average round size", loc="left", color=INK, weight="bold", pad=12)
    mean_ax.set_xlabel("USD millions  |  Shading marks the target range", loc="left", color=MUTED, labelpad=8)

    market_ax, sector_ax = axes[1]
    pool = result.markets.loc[result.markets["in_market_pool"]].iloc[::-1]
    capital_unit = 1e9 if not pool.empty and pool["total_raised_usd"].max() >= 1e9 else 1e6
    market_ax.barh(
        pool["country_code"], pool["total_raised_usd"] / capital_unit,
        color=[ACCENT if flag else SECONDARY for flag in pool["shortlisted"]], height=0.63,
    )
    market_ax.set_title("Global markets by capital raised", loc="left", color=INK, weight="bold", pad=12)
    market_ax.set_xlabel("USD billions" if capital_unit == 1e9 else "USD millions", loc="left", color=MUTED, labelpad=8)
    market_ax.xaxis.set_major_formatter(FuncFormatter(lambda value, _: f"{value:,.0f}" if capital_unit == 1e9 else f"{value:,.3g}"))
    for ax in (share_ax, mean_ax, market_ax):
        ax.grid(axis="x", color="#DCE6E8", linewidth=0.8)
        ax.set_xlim(left=0)

    sector_ax.set_title("Top sectors by eligible round count", loc="left", color=INK, weight="bold", pad=12)
    top_sectors = result.sectors.loc[result.sectors["sector_rank"].le(3)]
    if top_sectors.empty:
        sector_ax.set_axis_off()
        sector_ax.text(0, 0.7, "No eligible sector rounds in shortlisted markets.", color=MUTED)
        return fig

    matrix = top_sectors.pivot(index="sector", columns="country_code", values="round_count")
    matrix = matrix.reindex(columns=result.market_summary["country_code"])
    matrix = matrix.loc[matrix.max(axis=1).sort_values(ascending=False, kind="stable").index]
    max_count = matrix.max().max()
    colors = LinearSegmentedColormap.from_list("sector_counts", ["#E1EFED", ACCENT])
    sector_ax.imshow(matrix.to_numpy(dtype=float, na_value=float("nan")), cmap=colors, vmin=0, vmax=max_count, aspect="auto")
    sector_ax.set_xticks(range(len(matrix.columns)), matrix.columns)
    sector_ax.set_yticks(range(len(matrix.index)), [fill(label, 24) for label in matrix.index], fontsize=8)
    for row, values in enumerate(matrix.itertuples(index=False, name=None)):
        for column, value in enumerate(values):
            if pd.notna(value):
                color = "white" if value >= max_count * 0.60 else INK
                sector_ax.text(column, row, f"{value:,.0f}", ha="center", va="center", color=color, weight="bold")
    return fig


def write_report(result: ScreenResult, output_dir: Path) -> None:
    output_dir.mkdir(parents=True, exist_ok=True)
    for name in ("funding_types", "markets", "market_summary", "sectors", "company_leaders"):
        getattr(result, name).to_csv(output_dir / f"{name}.csv", index=False, float_format="%.6f")
    audit = {
        "config": asdict(result.config),
        "selected_funding_type": result.selected_funding_type,
        "quality": result.quality,
    }
    (output_dir / "audit.json").write_text(json.dumps(audit, indent=2) + "\n", encoding="utf-8")
    make_dashboard(result).savefig(output_dir / "dashboard.png", dpi=150)
