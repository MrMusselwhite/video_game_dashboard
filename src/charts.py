"""
Phase 4+: Reusable Plotly Charting Engine for the Steam Video Game Dashboard.
Styled with the Personal-Website design tokens (white canvas, warm surfaces,
deep teal #16624f accent, Space Grotesk & JetBrains Mono typography, WCAG-safe contrast).
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

# ---------------------------------------------------------------------------
# Design Tokens & Accessible Color Palettes
# ---------------------------------------------------------------------------

DESIGN_TOKENS: dict[str, str] = {
    "bg": "#ffffff",
    "surface": "#f7f7f5",
    "media": "#e9e9e5",
    "border": "#e4e4e0",
    "text": "#17181a",
    "text_soft": "#34363a",
    "text_muted": "#5e6165",
    "accent": "#16624f",
    "accent_strong": "#0f4a3b",
    "font_body": '"Space Grotesk", system-ui, -apple-system, "Segoe UI", Roboto, sans-serif',
    "font_mono": '"JetBrains Mono", ui-monospace, "SF Mono", Menlo, Consolas, monospace',
}

# Colorblind-safe, high-contrast palettes on #ffffff
STUDIO_TIER_COLORS: dict[str, str] = {
    "Indie": "#16624f",  # Signature deep teal
    "AA": "#b45309",     # Warm amber / ochre
    "AAA": "#3730a3",    # Deep indigo
}

STUDIO_TIER_ORDER: list[str] = ["Indie", "AA", "AAA"]

RATING_TIER_COLORS: dict[str, str] = {
    "Overwhelmingly Positive": "#0f4a3b",
    "Very Positive": "#16624f",
    "Mostly Positive": "#0369a1",
    "Mixed": "#b45309",
    "Mostly Negative": "#be123c",
    "Overwhelmingly Negative": "#881337",
    "Unrated": "#94a3b8",
}

RATING_TIER_ORDER: list[str] = [
    "Overwhelmingly Positive",
    "Very Positive",
    "Mostly Positive",
    "Mixed",
    "Mostly Negative",
    "Overwhelmingly Negative",
    "Unrated",
]

PLAYTIME_TIER_COLORS: dict[str, str] = {
    "Quick (<5h)": "#64748b",
    "Medium (5-20h)": "#0369a1",
    "Long (20-50h)": "#b45309",
    "Endless (50h+)": "#16624f",
}

PLAYTIME_TIER_ORDER: list[str] = [
    "Quick (<5h)",
    "Medium (5-20h)",
    "Long (20-50h)",
    "Endless (50h+)",
]

GENRE_COLOR_SEQUENCE: list[str] = [
    "#16624f",
    "#b45309",
    "#3730a3",
    "#be123c",
    "#0369a1",
    "#4d7c0f",
    "#7e22ce",
    "#c2410c",
    "#0f766e",
    "#475569",
]

USER_SCORE_CONTINUOUS_SCALE: list[tuple[float, str]] = [
    (0.0, "#be123c"),
    (0.45, "#b45309"),
    (0.72, "#0369a1"),
    (1.0, "#16624f"),
]

# ---------------------------------------------------------------------------
# Scatter Metric Registry, Color/Size Options & Story Presets
# ---------------------------------------------------------------------------

SCATTER_NUMERIC_METRICS: dict[str, dict[str, Any]] = {
    "avg_playtime_hours": {
        "label": "Avg Playtime (Hours)",
        "short_label": "Avg Playtime",
        "default_log": True,
        "tickprefix": "",
        "ticksuffix": "h",
        "is_score": False,
    },
    "median_playtime_hours": {
        "label": "Median Playtime (Hours)",
        "short_label": "Median Playtime",
        "default_log": True,
        "tickprefix": "",
        "ticksuffix": "h",
        "is_score": False,
    },
    "price": {
        "label": "Price ($ USD)",
        "short_label": "Price",
        "default_log": False,
        "tickprefix": "$",
        "ticksuffix": "",
        "is_score": False,
    },
    "review_score_pct": {
        "label": "User Score (%)",
        "short_label": "User Score",
        "default_log": False,
        "tickprefix": "",
        "ticksuffix": "%",
        "is_score": True,
    },
    "wilson_score": {
        "label": "Wilson Score (%)",
        "short_label": "Wilson Score",
        "default_log": False,
        "tickprefix": "",
        "ticksuffix": "%",
        "is_score": True,
    },
    "metacritic_score": {
        "label": "Metacritic Score",
        "short_label": "Metacritic",
        "default_log": False,
        "tickprefix": "",
        "ticksuffix": "",
        "is_score": True,
    },
    "hours_per_dollar": {
        "label": "Value (Hours per $)",
        "short_label": "Value (hrs/$)",
        "default_log": True,
        "tickprefix": "",
        "ticksuffix": "",
        "is_score": False,
    },
    "total_reviews": {
        "label": "Total Reviews",
        "short_label": "Total Reviews",
        "default_log": True,
        "tickprefix": "",
        "ticksuffix": "",
        "is_score": False,
    },
    "peak_ccu": {
        "label": "Peak Players (CCU)",
        "short_label": "Peak Players",
        "default_log": True,
        "tickprefix": "",
        "ticksuffix": "",
        "is_score": False,
    },
    "release_year": {
        "label": "Release Year",
        "short_label": "Release Year",
        "default_log": False,
        "tickprefix": "",
        "ticksuffix": "",
        "is_score": False,
    },
}

SCATTER_COLOR_OPTIONS: dict[str, str] = {
    "studio_tier": "Studio Tier (Indie / AA / AAA)",
    "primary_genre": "Primary Genre",
    "steam_rating_tier": "Steam Rating Tier",
    "playtime_tier": "Playtime Tier",
    "review_score_pct": "User Score (%)",
}

SCATTER_SIZE_OPTIONS: dict[str | None, str] = {
    "total_reviews": "Total Reviews (log-scaled)",
    "peak_ccu": "Peak Players (log-scaled)",
    "avg_playtime_hours": "Avg Playtime (log-scaled)",
    "review_score_pct": "User Score (%)",
    None: "Uniform Size",
}

SCATTER_PRESETS: dict[str, dict[str, Any]] = {
    "playtime_vs_score": {
        "button_label": "⏱️ Playtime vs. User Score",
        "title": "Playtime Engagement vs. Steam User Score",
        "subtitle": "Compare average playtime (log scale) against player approval to spot short masterpieces and endless favorites.",
        "x": "avg_playtime_hours",
        "y": "review_score_pct",
        "color": "studio_tier",
        "size": "total_reviews",
        "log_x": True,
        "log_y": False,
        "guide_mode": "quadrants",
        "quadrant_labels": ("Quick Gems", "Endless Favorites"),
    },
    "price_vs_score": {
        "button_label": "💵 Price vs. User Score",
        "title": "Store Price vs. Steam User Score",
        "subtitle": "Does paying more buy better player reception? Spot high-rated budget gems alongside premium releases.",
        "x": "price",
        "y": "review_score_pct",
        "color": "studio_tier",
        "size": "total_reviews",
        "log_x": False,
        "log_y": False,
        "guide_mode": "quadrants",
        "quadrant_labels": ("Budget Gems", "Acclaimed Premium"),
    },
    "reviews_vs_score": {
        "button_label": "⭐ Reviews vs. User Score",
        "title": "Review Volume vs. Steam User Score",
        "subtitle": "Discover under-the-radar hidden gems with high User Scores next to mainstream blockbusters.",
        "x": "total_reviews",
        "y": "review_score_pct",
        "color": "studio_tier",
        "size": "avg_playtime_hours",
        "log_x": True,
        "log_y": False,
        "guide_mode": "quadrants",
        "quadrant_labels": ("Hidden Gems", "Mainstream Classics"),
    },
    "critic_vs_player": {
        "button_label": "🎯 Critic vs. User Score",
        "title": "Metacritic Critics vs. Steam User Score",
        "subtitle": "Where do critics and players agree or clash? Points above the diagonal were rated higher by Steam players.",
        "x": "metacritic_score",
        "y": "review_score_pct",
        "color": "studio_tier",
        "size": "total_reviews",
        "log_x": False,
        "log_y": False,
        "guide_mode": "parity",
        "quadrant_labels": None,
    },
}


@dataclass
class ScatterBuildResult:
    """Structured output of build_scatter_figure for clean UI rendering & testing."""

    fig: go.Figure | None
    plotted_count: int
    eligible_count: int
    total_matching_count: int
    excluded_missing_count: int
    summary_bullets: list[str]
    exclusion_note: str | None = None


def format_metric_value(col: str, val: float) -> str:
    """Format a scalar metric value cleanly for insight chips and labels."""
    if col == "price":
        return f"${val:.2f}"
    if col in ("review_score_pct", "wilson_score"):
        return f"{val:.1f}%"
    if col == "metacritic_score":
        return f"{val:.0f}/100"
    if col in ("avg_playtime_hours", "median_playtime_hours"):
        return f"{val:.1f}h"
    if col == "hours_per_dollar":
        return f"{val:.2f} hrs/$"
    if col in ("total_reviews", "peak_ccu"):
        return f"{val:,.0f}"
    if col == "release_year":
        return f"{val:.0f}"
    return f"{val:.2f}"


def detect_matching_preset(
    x_col: str,
    y_col: str,
    color_col: str,
    size_col: str | None,
    log_x: bool,
    log_y: bool,
) -> str | None:
    """Return the preset key if current scatter configuration matches one of the 4 presets."""
    for key, spec in SCATTER_PRESETS.items():
        if (
            spec["x"] == x_col
            and spec["y"] == y_col
            and spec["color"] == color_col
            and spec["size"] == size_col
            and spec["log_x"] == log_x
            and spec["log_y"] == log_y
        ):
            return key
    return None


def apply_portfolio_plotly_theme(fig: go.Figure) -> go.Figure:
    """Apply consistent Personal-Website design tokens to any Plotly figure."""
    fig.update_layout(
        paper_bgcolor=DESIGN_TOKENS["bg"],
        plot_bgcolor=DESIGN_TOKENS["bg"],
        font=dict(
            family=DESIGN_TOKENS["font_body"],
            color=DESIGN_TOKENS["text"],
            size=13,
        ),
        margin=dict(l=56, r=24, t=44, b=54),
        hoverlabel=dict(
            bgcolor="#ffffff",
            bordercolor=DESIGN_TOKENS["border"],
            font=dict(
                family=DESIGN_TOKENS["font_body"],
                size=12.5,
                color=DESIGN_TOKENS["text"],
            ),
            align="left",
        ),
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.02,
            xanchor="left",
            x=0.0,
            bgcolor="rgba(255,255,255,0.85)",
            borderwidth=0,
            font=dict(size=12.5, color=DESIGN_TOKENS["text_soft"]),
            itemsizing="constant",
        ),
    )

    axis_style = dict(
        showgrid=True,
        gridcolor=DESIGN_TOKENS["border"],
        gridwidth=1,
        zeroline=False,
        linecolor=DESIGN_TOKENS["border"],
        linewidth=1,
        tickfont=dict(
            family=DESIGN_TOKENS["font_mono"],
            size=11.5,
            color=DESIGN_TOKENS["text_muted"],
        ),
        title_font=dict(
            family=DESIGN_TOKENS["font_body"],
            size=13,
            color=DESIGN_TOKENS["text_soft"],
        ),
    )
    fig.update_xaxes(**axis_style)
    fig.update_yaxes(**axis_style)
    return fig


def _format_price_series(df: pd.DataFrame) -> pd.Series:
    """Format price labels consistently with Tab 1 ('Free', '$19.99', 'N/A')."""
    labels: list[str] = []
    for price_val, is_free in zip(df["price"], df["is_free"]):
        if int(is_free or 0) == 1:
            labels.append("Free")
        elif pd.isna(price_val):
            labels.append("N/A (Delisted)")
        else:
            labels.append(f"${float(price_val):.2f}")
    return pd.Series(labels, index=df.index)


def _compute_plot_size(series: pd.Series, size_col: str) -> pd.Series:
    """Transform size metric into readable, balanced bubble areas."""
    numeric = pd.to_numeric(series, errors="coerce")
    if size_col == "review_score_pct":
        # Gently emphasize higher scores without letting lower scores disappear
        norm = (numeric.fillna(50.0).clip(lower=0.0, upper=100.0) / 100.0) ** 2
        return norm.clip(lower=0.18)
    # Heavy-tailed counts & hours (total_reviews, peak_ccu, avg_playtime_hours)
    return np.log10(numeric.fillna(0.0).clip(lower=0.0) + 1.0) + 0.35


def _build_summary_bullets(
    plot_df: pd.DataFrame,
    preset_key: str | None,
    x_col: str,
    y_col: str,
) -> list[str]:
    """Compute concise, dynamic takeaway chips from the plotted slice."""
    if plot_df.empty:
        return []

    med_x = float(plot_df[x_col].median())
    med_y = float(plot_df[y_col].median())

    if preset_key == "playtime_vs_score":
        pct_90 = float((plot_df["review_score_pct"] >= 90.0).mean() * 100.0)
        return [
            f"Median Playtime: {med_x:.1f}h",
            f"Median User Score: {med_y:.1f}%",
            f"90%+ User Score: {pct_90:.1f}%",
        ]

    if preset_key == "price_vs_score":
        free_cnt = int((plot_df["is_free"] == 1).sum())
        return [
            f"Median Price: ${med_x:.2f}",
            f"Free-to-Play in View: {free_cnt:,}",
            f"Median User Score: {med_y:.1f}%",
        ]

    if preset_key == "reviews_vs_score":
        hidden_gems = int(
            ((plot_df["total_reviews"] < 1000) & (plot_df["review_score_pct"] >= 90.0)).sum()
        )
        return [
            f"Median Reviews: {med_x:,.0f}",
            f"Median User Score: {med_y:.1f}%",
            f"Hidden Gems (<1k rev, ≥90%): {hidden_gems:,}",
        ]

    if preset_key == "critic_vs_player":
        diff = plot_df["review_score_pct"] - plot_df["metacritic_score"]
        pct_players_higher = float((diff > 0).mean() * 100.0)
        pct_critics_higher = float((diff < 0).mean() * 100.0)
        avg_gap = float(diff.mean())
        return [
            f"Players > Critics: {pct_players_higher:.1f}%",
            f"Critics > Players: {pct_critics_higher:.1f}%",
            f"Avg Gap (Player − Critic): {avg_gap:+.1f} pts",
        ]

    x_short = SCATTER_NUMERIC_METRICS[x_col]["short_label"]
    y_short = SCATTER_NUMERIC_METRICS[y_col]["short_label"]
    return [
        f"Median {x_short}: {format_metric_value(x_col, med_x)}",
        f"Median {y_short}: {format_metric_value(y_col, med_y)}",
    ]


def build_scatter_figure(
    games_df: pd.DataFrame,
    x_col: str,
    y_col: str,
    color_col: str = "studio_tier",
    size_col: str | None = "total_reviews",
    log_x: bool = False,
    log_y: bool = False,
    max_points: int | None = 1500,
    show_all: bool = False,
    show_guides: bool = True,
    preset_key: str | None = None,
) -> ScatterBuildResult:
    """
    Build a styled, click-selectable WebGL Plotly scatter plot from filtered games_df.

    Preserves the caller's sort order when slicing to `max_points`, handles NULL and
    non-positive log-axis values cleanly, embeds `app_id` in `customdata[0]` for
    click-to-modal inspection, and adds optional quadrant or parity analytical guides.
    """
    total_matching = len(games_df)
    if total_matching == 0:
        return ScatterBuildResult(
            fig=None,
            plotted_count=0,
            eligible_count=0,
            total_matching_count=0,
            excluded_missing_count=0,
            summary_bullets=[],
            exclusion_note=None,
        )

    # 1. Drop rows missing required X/Y values (or <= 0 on log axes)
    x_vals = pd.to_numeric(games_df[x_col], errors="coerce")
    y_vals = pd.to_numeric(games_df[y_col], errors="coerce")
    valid_mask = x_vals.notna() & y_vals.notna()

    reasons: list[str] = []
    if x_vals.isna().any() or y_vals.isna().any():
        missing_cols: list[str] = []
        if x_vals.isna().any():
            missing_cols.append(SCATTER_NUMERIC_METRICS[x_col]["short_label"])
        if y_vals.isna().any() and y_col != x_col:
            missing_cols.append(SCATTER_NUMERIC_METRICS[y_col]["short_label"])
        reasons.append(f"missing {' / '.join(missing_cols)}")

    if log_x:
        non_pos_x = x_vals.notna() & (x_vals <= 0)
        if non_pos_x.any():
            valid_mask &= x_vals > 0
            reasons.append(f"{SCATTER_NUMERIC_METRICS[x_col]['short_label']} ≤ 0 on log axis")

    if log_y:
        non_pos_y = y_vals.notna() & (y_vals <= 0)
        if non_pos_y.any():
            valid_mask &= y_vals > 0
            reasons.append(f"{SCATTER_NUMERIC_METRICS[y_col]['short_label']} ≤ 0 on log axis")

    valid_df = games_df.loc[valid_mask]
    eligible_count = len(valid_df)
    excluded_missing_count = total_matching - eligible_count
    exclusion_note = (
        f"{excluded_missing_count:,} excluded ({'; '.join(reasons)})"
        if excluded_missing_count > 0 and reasons
        else None
    )

    if eligible_count == 0:
        return ScatterBuildResult(
            fig=None,
            plotted_count=0,
            eligible_count=0,
            total_matching_count=total_matching,
            excluded_missing_count=excluded_missing_count,
            summary_bullets=[],
            exclusion_note=exclusion_note,
        )

    # 2. Apply point limit (preserving SQL sort order) unless show_all=True
    if not show_all and max_points is not None and eligible_count > max_points:
        plot_df = valid_df.iloc[:max_points].copy()
    else:
        plot_df = valid_df.copy()

    plotted_count = len(plot_df)

    # 3. Prepare hover-formatted columns & bubble sizes
    plot_df["_price_label"] = _format_price_series(plot_df)
    plot_df["_score_label"] = plot_df["review_score_pct"].apply(
        lambda v: f"{float(v):.1f}%" if pd.notna(v) else "Unrated"
    )
    plot_df["_meta_label"] = plot_df["metacritic_score"].apply(
        lambda v: f"{int(v)} / 100" if pd.notna(v) else "—"
    )
    plot_df["_hpd_label"] = plot_df["hours_per_dollar"].apply(
        lambda v: f"{float(v):.1f} hrs/$" if pd.notna(v) else "—"
    )

    is_continuous_color = color_col == "review_score_pct"
    if not is_continuous_color:
        plot_df[color_col] = plot_df[color_col].fillna("Unknown").astype(str)

    size_arg: str | None = None
    if size_col is not None and size_col in plot_df.columns:
        plot_df["_plot_size"] = _compute_plot_size(plot_df[size_col], size_col)
        size_arg = "_plot_size"

    # 4. Configure color maps & category order
    px_kwargs: dict[str, Any] = {}
    if is_continuous_color:
        px_kwargs["color_continuous_scale"] = USER_SCORE_CONTINUOUS_SCALE
        px_kwargs["range_color"] = [
            max(0.0, float(plot_df["review_score_pct"].min())),
            100.0,
        ]
    elif color_col == "studio_tier":
        px_kwargs["color_discrete_map"] = STUDIO_TIER_COLORS
        px_kwargs["category_orders"] = {"studio_tier": STUDIO_TIER_ORDER}
    elif color_col == "steam_rating_tier":
        px_kwargs["color_discrete_map"] = RATING_TIER_COLORS
        px_kwargs["category_orders"] = {"steam_rating_tier": RATING_TIER_ORDER}
    elif color_col == "playtime_tier":
        px_kwargs["color_discrete_map"] = PLAYTIME_TIER_COLORS
        px_kwargs["category_orders"] = {"playtime_tier": PLAYTIME_TIER_ORDER}
    else:
        px_kwargs["color_discrete_sequence"] = GENRE_COLOR_SEQUENCE

    x_spec = SCATTER_NUMERIC_METRICS[x_col]
    y_spec = SCATTER_NUMERIC_METRICS[y_col]
    size_max = 15 if plotted_count > 2500 else 20
    marker_opacity = 0.65 if plotted_count > 3000 else 0.78

    custom_cols = [
        "app_id",              # 0 - clicked game identifier
        "name",                # 1
        "release_year",        # 2
        "studio_tier",         # 3
        "primary_genre",       # 4
        "_score_label",        # 5
        "total_reviews",       # 6
        "avg_playtime_hours",  # 7
        "_price_label",        # 8
        "_meta_label",         # 9
        "_hpd_label",          # 10
    ]

    fig = px.scatter(
        plot_df,
        x=x_col,
        y=y_col,
        color=color_col,
        size=size_arg,
        size_max=size_max,
        log_x=log_x,
        log_y=log_y,
        custom_data=custom_cols,
        render_mode="webgl",
        opacity=marker_opacity,
        labels={
            x_col: x_spec["label"],
            y_col: y_spec["label"],
            color_col: SCATTER_COLOR_OPTIONS.get(color_col, color_col),
        },
        **px_kwargs,
    )

    # 5. Clean custom hover template & marker polish
    hover_template = (
        "<b>%{customdata[1]}</b> (%{customdata[2]})<br>"
        "<span style='color:#5e6165'>%{customdata[3]} · %{customdata[4]}</span><br>"
        "User Score: <b>%{customdata[5]}</b> (%{customdata[6]:,} reviews)<br>"
        "Metacritic: <b>%{customdata[9]}</b><br>"
        "Avg Playtime: <b>%{customdata[7]:.1f}h</b> · Price: <b>%{customdata[8]}</b><br>"
        "Value: <b>%{customdata[10]}</b><br>"
        "<span style='color:#16624f'><i>Click point to open Game Details</i></span>"
        "<extra></extra>"
    )

    marker_updates: dict[str, Any] = {
        "line": dict(width=0.6, color="rgba(255,255,255,0.75)"),
    }
    if size_arg is None:
        marker_updates["size"] = 7 if plotted_count > 3000 else 9

    fig.update_traces(
        hovertemplate=hover_template,
        marker=marker_updates,
        selected=dict(marker=dict(opacity=1.0)),
        unselected=dict(marker=dict(opacity=0.22)),
    )

    apply_portfolio_plotly_theme(fig)

    # Format axis prefixes/suffixes & heights
    fig.update_layout(
        height=560,
        clickmode="event+select",
        dragmode="zoom",
        legend_title_text="",
    )
    if is_continuous_color:
        fig.update_layout(
            coloraxis_colorbar=dict(
                title="User Score %",
                thickness=12,
                len=0.75,
                tickfont=dict(
                    family=DESIGN_TOKENS["font_mono"],
                    size=11,
                    color=DESIGN_TOKENS["text_muted"],
                ),
            )
        )

    fig.update_xaxes(
        tickprefix=x_spec["tickprefix"],
        ticksuffix=x_spec["ticksuffix"],
    )
    fig.update_yaxes(
        tickprefix=y_spec["tickprefix"],
        ticksuffix=y_spec["ticksuffix"],
    )

    # 6. Dynamic axis framing for score metrics (avoids wasted whitespace when score >= 70%)
    guide_mode = (
        SCATTER_PRESETS[preset_key]["guide_mode"]
        if preset_key in SCATTER_PRESETS
        else ("parity" if x_col == "metacritic_score" and y_col == "review_score_pct" else "quadrants")
    )

    if guide_mode == "parity" and not log_x and not log_y:
        min_both = min(float(plot_df[x_col].min()), float(plot_df[y_col].min()))
        diag_min = max(0.0, math.floor((min_both - 3.0) / 5.0) * 5.0)
        fig.update_xaxes(range=[diag_min, 101.5])
        fig.update_yaxes(range=[diag_min, 101.5])
    else:
        if y_spec["is_score"] and not log_y:
            y_min = max(0.0, math.floor(float(plot_df[y_col].min()) - 2.0))
            y_max = min(101.5, math.ceil(float(plot_df[y_col].max()) + 1.5))
            if y_max - y_min >= 4.0:
                fig.update_yaxes(range=[y_min, y_max])
        if x_spec["is_score"] and not log_x:
            x_min = max(0.0, math.floor(float(plot_df[x_col].min()) - 2.0))
            x_max = min(101.5, math.ceil(float(plot_df[x_col].max()) + 1.5))
            if x_max - x_min >= 4.0:
                fig.update_xaxes(range=[x_min, x_max])

    # 7. Analytical reference overlays (Parity diagonal or Median Quadrants)
    if show_guides and plotted_count >= 2:
        if guide_mode == "parity" and not log_x and not log_y:
            min_both = min(float(plot_df[x_col].min()), float(plot_df[y_col].min()))
            diag_min = max(0.0, math.floor((min_both - 3.0) / 5.0) * 5.0)
            fig.add_shape(
                type="line",
                xref="x",
                yref="y",
                x0=diag_min,
                y0=diag_min,
                x1=100.0,
                y1=100.0,
                line=dict(color=DESIGN_TOKENS["text_muted"], width=1.5, dash="dash"),
                opacity=0.65,
                layer="below",
            )
            fig.add_annotation(
                xref="paper",
                yref="paper",
                x=0.02,
                y=0.97,
                text="▲ Players rated higher",
                showarrow=False,
                xanchor="left",
                yanchor="top",
                font=dict(
                    family=DESIGN_TOKENS["font_mono"],
                    size=11,
                    color=DESIGN_TOKENS["accent"],
                ),
                bgcolor="rgba(255,255,255,0.82)",
                borderpad=3,
            )
            fig.add_annotation(
                xref="paper",
                yref="paper",
                x=0.98,
                y=0.03,
                text="▼ Critics rated higher",
                showarrow=False,
                xanchor="right",
                yanchor="bottom",
                font=dict(
                    family=DESIGN_TOKENS["font_mono"],
                    size=11,
                    color=DESIGN_TOKENS["text_muted"],
                ),
                bgcolor="rgba(255,255,255,0.82)",
                borderpad=3,
            )
        else:
            med_x = float(plot_df[x_col].median())
            med_y = float(plot_df[y_col].median())
            x_ok = (not log_x) or (med_x > 0)
            y_ok = (not log_y) or (med_y > 0)

            if x_ok:
                fig.add_shape(
                    type="line",
                    xref="x",
                    yref="paper",
                    x0=med_x,
                    x1=med_x,
                    y0=0.0,
                    y1=1.0,
                    line=dict(color=DESIGN_TOKENS["text_muted"], width=1.2, dash="dot"),
                    opacity=0.5,
                    layer="below",
                )
            if y_ok:
                fig.add_shape(
                    type="line",
                    xref="paper",
                    yref="y",
                    x0=0.0,
                    x1=1.0,
                    y0=med_y,
                    y1=med_y,
                    line=dict(color=DESIGN_TOKENS["text_muted"], width=1.2, dash="dot"),
                    opacity=0.5,
                    layer="below",
                )

            quadrant_labels = (
                SCATTER_PRESETS[preset_key].get("quadrant_labels")
                if preset_key in SCATTER_PRESETS
                else None
            )
            if quadrant_labels:
                top_left, top_right = quadrant_labels
                fig.add_annotation(
                    xref="paper",
                    yref="paper",
                    x=0.02,
                    y=0.97,
                    text=top_left,
                    showarrow=False,
                    xanchor="left",
                    yanchor="top",
                    font=dict(
                        family=DESIGN_TOKENS["font_mono"],
                        size=11,
                        color=DESIGN_TOKENS["text_muted"],
                    ),
                    bgcolor="rgba(255,255,255,0.82)",
                    borderpad=3,
                )
                fig.add_annotation(
                    xref="paper",
                    yref="paper",
                    x=0.98,
                    y=0.97,
                    text=top_right,
                    showarrow=False,
                    xanchor="right",
                    yanchor="top",
                    font=dict(
                        family=DESIGN_TOKENS["font_mono"],
                        size=11,
                        color=DESIGN_TOKENS["accent"],
                    ),
                    bgcolor="rgba(255,255,255,0.82)",
                    borderpad=3,
                )

    summary_bullets = _build_summary_bullets(plot_df, preset_key, x_col, y_col)
    return ScatterBuildResult(
        fig=fig,
        plotted_count=plotted_count,
        eligible_count=eligible_count,
        total_matching_count=total_matching,
        excluded_missing_count=excluded_missing_count,
        summary_bullets=summary_bullets,
        exclusion_note=exclusion_note,
    )


# ---------------------------------------------------------------------------
# Phase 5: Tab 3 — Genre & Studio Landscape Chart Builders
# ---------------------------------------------------------------------------

GENRE_RANKING_METRICS: dict[str, dict[str, str]] = {
    "avg_playtime_hours": {
        "label": "Avg Playtime (Hours)",
        "short_label": "Avg Playtime",
        "tickprefix": "",
        "ticksuffix": "h",
    },
    "avg_review_score_pct": {
        "label": "Avg User Score (%)",
        "short_label": "Avg User Score",
        "tickprefix": "",
        "ticksuffix": "%",
    },
    "avg_price": {
        "label": "Avg Price ($ USD)",
        "short_label": "Avg Price",
        "tickprefix": "$",
        "ticksuffix": "",
    },
    "avg_hours_per_dollar": {
        "label": "Value (Hours per $)",
        "short_label": "Value (hrs/$)",
        "tickprefix": "",
        "ticksuffix": "",
    },
    "game_count": {
        "label": "Number of Games",
        "short_label": "Games",
        "tickprefix": "",
        "ticksuffix": "",
    },
    "indie_share_pct": {
        "label": "Indie Share (%)",
        "short_label": "Indie Share",
        "tickprefix": "",
        "ticksuffix": "%",
    },
}

STUDIO_COMPARISON_METRICS: dict[str, dict[str, str]] = {
    "avg_price": {
        "label": "Avg Price ($ USD)",
        "short_label": "Avg Price",
        "tickprefix": "$",
        "ticksuffix": "",
    },
    "avg_review_score_pct": {
        "label": "Avg User Score (%)",
        "short_label": "Avg User Score",
        "tickprefix": "",
        "ticksuffix": "%",
    },
    "avg_playtime_hours": {
        "label": "Avg Playtime (Hours)",
        "short_label": "Avg Playtime",
        "tickprefix": "",
        "ticksuffix": "h",
    },
    "avg_hours_per_dollar": {
        "label": "Value (Hours per $)",
        "short_label": "Value (hrs/$)",
        "tickprefix": "",
        "ticksuffix": "",
    },
    "game_count": {
        "label": "Number of Games",
        "short_label": "Games",
        "tickprefix": "",
        "ticksuffix": "",
    },
}


def _format_landscape_value(metric_col: str, val: float) -> str:
    """Format aggregated landscape values consistently for bar labels and tooltips."""
    if metric_col == "avg_price":
        return f"${val:.2f}"
    if metric_col in ("avg_review_score_pct", "indie_share_pct"):
        return f"{val:.1f}%"
    if metric_col == "avg_playtime_hours":
        return f"{val:.1f}h"
    if metric_col == "avg_hours_per_dollar":
        return f"{val:.2f} hrs/$"
    if metric_col == "game_count":
        return f"{val:,.0f}"
    return f"{val:.2f}"


def build_genre_ranking_figure(
    genre_df: pd.DataFrame,
    metric_col: str = "avg_playtime_hours",
) -> go.Figure | None:
    """
    Build a Horizontal Genre Ranking Bar Chart sorted descending by `metric_col`.
    Highlights the leading genre in deep teal (#16624f) and shows full genre metrics on hover.
    """
    if genre_df.empty or metric_col not in genre_df.columns:
        return None

    spec = GENRE_RANKING_METRICS[metric_col]
    plot_df = genre_df.copy()
    plot_df[metric_col] = pd.to_numeric(plot_df[metric_col], errors="coerce")
    plot_df = plot_df.dropna(subset=[metric_col])
    if plot_df.empty:
        return None

    # Sort ascending so the highest-ranked genre appears at the top of the horizontal bar chart
    plot_df = plot_df.sort_values(metric_col, ascending=True).reset_index(drop=True)

    max_val = float(plot_df[metric_col].max())
    bar_colors = [
        DESIGN_TOKENS["accent"] if idx == len(plot_df) - 1 else "#8eb4a8"
        for idx in range(len(plot_df))
    ]
    text_labels = [_format_landscape_value(metric_col, float(v)) for v in plot_df[metric_col]]

    custom_data = np.column_stack(
        [
            plot_df["game_count"].fillna(0).astype(int),
            plot_df["avg_review_score_pct"].apply(
                lambda v: f"{float(v):.1f}%" if pd.notna(v) else "—"
            ),
            plot_df["avg_metacritic_score"].apply(
                lambda v: f"{float(v):.0f}/100" if pd.notna(v) else "—"
            ),
            plot_df["avg_playtime_hours"].apply(
                lambda v: f"{float(v):.1f}h" if pd.notna(v) else "—"
            ),
            plot_df["avg_price"].apply(
                lambda v: f"${float(v):.2f}" if pd.notna(v) else "—"
            ),
            plot_df["avg_hours_per_dollar"].apply(
                lambda v: f"{float(v):.2f} hrs/$" if pd.notna(v) else "—"
            ),
            plot_df["indie_share_pct"].apply(
                lambda v: f"{float(v):.1f}%" if pd.notna(v) else "—"
            ),
        ]
    )

    fig = go.Figure(
        data=[
            go.Bar(
                x=plot_df[metric_col],
                y=plot_df["genre"],
                orientation="h",
                marker=dict(color=bar_colors, line=dict(width=0)),
                text=text_labels,
                textposition="outside",
                textfont=dict(
                    family=DESIGN_TOKENS["font_mono"],
                    size=11.5,
                    color=DESIGN_TOKENS["text_soft"],
                ),
                cliponaxis=False,
                customdata=custom_data,
                hovertemplate=(
                    "<b>%{y}</b><br>"
                    "Games: <b>%{customdata[0]:,}</b> · Indie Share: <b>%{customdata[6]}</b><br>"
                    "Avg User Score: <b>%{customdata[1]}</b> · Metacritic: <b>%{customdata[2]}</b><br>"
                    "Avg Playtime: <b>%{customdata[3]}</b> · Avg Price: <b>%{customdata[4]}</b><br>"
                    "Value: <b>%{customdata[5]}</b>"
                    "<extra></extra>"
                ),
            )
        ]
    )

    apply_portfolio_plotly_theme(fig)
    chart_height = max(360, min(520, 44 * len(plot_df) + 84))
    fig.update_layout(
        height=chart_height,
        margin=dict(l=16, r=76, t=20, b=48),
        showlegend=False,
        bargap=0.28,
    )
    fig.update_xaxes(
        title_text=spec["label"],
        tickprefix=spec["tickprefix"],
        ticksuffix=spec["ticksuffix"],
        range=[0, max_val * 1.22 if max_val > 0 else 1.0],
    )
    fig.update_yaxes(
        title_text="",
        showgrid=False,
        automargin=True,
        tickfont=dict(
            family=DESIGN_TOKENS["font_body"],
            size=12.5,
            color=DESIGN_TOKENS["text"],
        ),
    )
    return fig


def build_genre_bubble_matrix_figure(genre_df: pd.DataFrame) -> go.Figure | None:
    """
    Build a Genre Bubble Matrix plotting Avg Playtime (X) vs. Avg User Score (Y),
    with bubble size proportional to Game Count and direct genre labels.
    """
    required = ("genre", "avg_playtime_hours", "avg_review_score_pct", "game_count")
    if genre_df.empty or any(col not in genre_df.columns for col in required):
        return None

    plot_df = genre_df.copy()
    for col in ("avg_playtime_hours", "avg_review_score_pct", "game_count"):
        plot_df[col] = pd.to_numeric(plot_df[col], errors="coerce")
    plot_df = plot_df.dropna(subset=["avg_playtime_hours", "avg_review_score_pct", "game_count"])
    plot_df = plot_df[plot_df["game_count"] > 0].reset_index(drop=True)
    if plot_df.empty:
        return None

    counts = plot_df["game_count"].to_numpy(dtype=float)
    sqrt_counts = np.sqrt(counts)
    min_s, max_s = float(sqrt_counts.min()), float(sqrt_counts.max())
    if max_s > min_s:
        marker_sizes = 18.0 + ((sqrt_counts - min_s) / (max_s - min_s)) * 34.0
    else:
        marker_sizes = np.full(len(plot_df), 30.0)

    colors = [
        GENRE_COLOR_SEQUENCE[i % len(GENRE_COLOR_SEQUENCE)] for i in range(len(plot_df))
    ]

    custom_data = np.column_stack(
        [
            plot_df["game_count"].astype(int),
            plot_df["avg_playtime_hours"].apply(lambda v: f"{float(v):.1f}h"),
            plot_df["avg_review_score_pct"].apply(lambda v: f"{float(v):.1f}%"),
            plot_df["avg_price"].apply(
                lambda v: f"${float(v):.2f}" if pd.notna(v) else "—"
            ),
            plot_df["avg_hours_per_dollar"].apply(
                lambda v: f"{float(v):.2f} hrs/$" if pd.notna(v) else "—"
            ),
            plot_df["indie_share_pct"].apply(
                lambda v: f"{float(v):.1f}%" if pd.notna(v) else "—"
            ),
        ]
    )

    fig = go.Figure(
        data=[
            go.Scatter(
                x=plot_df["avg_playtime_hours"],
                y=plot_df["avg_review_score_pct"],
                mode="markers+text",
                text=plot_df["genre"],
                textposition="top center",
                textfont=dict(
                    family=DESIGN_TOKENS["font_body"],
                    size=11.5,
                    color=DESIGN_TOKENS["text"],
                ),
                marker=dict(
                    size=marker_sizes,
                    color=colors,
                    opacity=0.82,
                    line=dict(width=1.4, color="#ffffff"),
                ),
                customdata=custom_data,
                hovertemplate=(
                    "<b>%{text}</b><br>"
                    "Games: <b>%{customdata[0]:,}</b> · Indie Share: <b>%{customdata[5]}</b><br>"
                    "Avg Playtime: <b>%{customdata[1]}</b> · Avg User Score: <b>%{customdata[2]}</b><br>"
                    "Avg Price: <b>%{customdata[3]}</b> · Value: <b>%{customdata[4]}</b>"
                    "<extra></extra>"
                ),
            )
        ]
    )

    apply_portfolio_plotly_theme(fig)
    fig.update_layout(
        height=440,
        margin=dict(l=56, r=28, t=24, b=52),
        showlegend=False,
    )

    # Pad X & Y ranges so large bubbles and direct text labels never clip at edges
    x_min, x_max = float(plot_df["avg_playtime_hours"].min()), float(plot_df["avg_playtime_hours"].max())
    y_min, y_max = float(plot_df["avg_review_score_pct"].min()), float(plot_df["avg_review_score_pct"].max())
    x_span = max(x_max - x_min, 4.0)
    y_span = max(y_max - y_min, 4.0)

    fig.update_xaxes(
        title_text="Avg Playtime (Hours)",
        ticksuffix="h",
        range=[max(0.0, x_min - x_span * 0.18), x_max + x_span * 0.22],
    )
    fig.update_yaxes(
        title_text="Avg User Score (%)",
        ticksuffix="%",
        range=[max(0.0, y_min - y_span * 0.22), min(101.5, y_max + y_span * 0.28)],
    )

    # Dashed median guides when at least 2 genres exist
    if len(plot_df) >= 2:
        med_x = float(plot_df["avg_playtime_hours"].median())
        med_y = float(plot_df["avg_review_score_pct"].median())
        fig.add_shape(
            type="line",
            xref="x",
            yref="paper",
            x0=med_x,
            x1=med_x,
            y0=0.0,
            y1=1.0,
            line=dict(color=DESIGN_TOKENS["text_muted"], width=1.2, dash="dot"),
            opacity=0.5,
            layer="below",
        )
        fig.add_shape(
            type="line",
            xref="paper",
            yref="y",
            x0=0.0,
            x1=1.0,
            y0=med_y,
            y1=med_y,
            line=dict(color=DESIGN_TOKENS["text_muted"], width=1.2, dash="dot"),
            opacity=0.5,
            layer="below",
        )
        fig.add_annotation(
            xref="paper",
            yref="paper",
            x=0.98,
            y=0.97,
            text="High Playtime · High Score",
            showarrow=False,
            xanchor="right",
            yanchor="top",
            font=dict(
                family=DESIGN_TOKENS["font_mono"],
                size=10.5,
                color=DESIGN_TOKENS["accent"],
            ),
            bgcolor="rgba(255,255,255,0.82)",
            borderpad=3,
        )

    return fig


def build_studio_comparison_figure(
    studio_df: pd.DataFrame,
    metric_col: str = "avg_price",
) -> go.Figure | None:
    """
    Build a Studio Tier comparison bar chart (Indie vs. AA vs. AAA) using
    the signature STUDIO_TIER_COLORS palette.
    """
    if studio_df.empty or metric_col not in studio_df.columns:
        return None

    spec = STUDIO_COMPARISON_METRICS[metric_col]
    plot_df = studio_df.copy()
    plot_df[metric_col] = pd.to_numeric(plot_df[metric_col], errors="coerce")
    plot_df = plot_df.dropna(subset=[metric_col])
    if plot_df.empty:
        return None

    order_map = {tier: idx for idx, tier in enumerate(STUDIO_TIER_ORDER)}
    plot_df["_order"] = plot_df["studio_tier"].map(lambda t: order_map.get(t, 99))
    plot_df = plot_df.sort_values("_order").reset_index(drop=True)

    max_val = float(plot_df[metric_col].max())
    bar_colors = [
        STUDIO_TIER_COLORS.get(tier, DESIGN_TOKENS["accent"])
        for tier in plot_df["studio_tier"]
    ]
    text_labels = [_format_landscape_value(metric_col, float(v)) for v in plot_df[metric_col]]

    custom_data = np.column_stack(
        [
            plot_df["game_count"].fillna(0).astype(int),
            plot_df["avg_price"].apply(
                lambda v: f"${float(v):.2f}" if pd.notna(v) else "—"
            ),
            plot_df["avg_review_score_pct"].apply(
                lambda v: f"{float(v):.1f}%" if pd.notna(v) else "—"
            ),
            plot_df["avg_metacritic_score"].apply(
                lambda v: f"{float(v):.0f}/100" if pd.notna(v) else "—"
            ),
            plot_df["avg_playtime_hours"].apply(
                lambda v: f"{float(v):.1f}h" if pd.notna(v) else "—"
            ),
            plot_df["avg_hours_per_dollar"].apply(
                lambda v: f"{float(v):.2f} hrs/$" if pd.notna(v) else "—"
            ),
        ]
    )

    fig = go.Figure(
        data=[
            go.Bar(
                x=plot_df["studio_tier"],
                y=plot_df[metric_col],
                marker=dict(color=bar_colors, line=dict(width=0)),
                width=0.52,
                text=text_labels,
                textposition="outside",
                textfont=dict(
                    family=DESIGN_TOKENS["font_mono"],
                    size=12,
                    color=DESIGN_TOKENS["text"],
                ),
                cliponaxis=False,
                customdata=custom_data,
                hovertemplate=(
                    "<b>%{x} Studios</b><br>"
                    "Games: <b>%{customdata[0]:,}</b><br>"
                    "Avg Price: <b>%{customdata[1]}</b> · Avg Playtime: <b>%{customdata[4]}</b><br>"
                    "Avg User Score: <b>%{customdata[2]}</b> · Metacritic: <b>%{customdata[3]}</b><br>"
                    "Value: <b>%{customdata[5]}</b>"
                    "<extra></extra>"
                ),
            )
        ]
    )

    apply_portfolio_plotly_theme(fig)
    fig.update_layout(
        height=340,
        margin=dict(l=52, r=20, t=28, b=42),
        showlegend=False,
    )
    fig.update_xaxes(
        title_text="",
        showgrid=False,
        tickfont=dict(
            family=DESIGN_TOKENS["font_body"],
            size=13,
            color=DESIGN_TOKENS["text"],
        ),
    )
    fig.update_yaxes(
        title_text=spec["label"],
        tickprefix=spec["tickprefix"],
        ticksuffix=spec["ticksuffix"],
        range=[0, max_val * 1.22 if max_val > 0 else 1.0],
    )
    return fig

