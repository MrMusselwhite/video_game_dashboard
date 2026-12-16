"""
Steam Video Game Explorer — Portfolio Dashboard
Built with Python, SQLite (parameterized SQL), Plotly, and Streamlit.
Visual identity aligned with Alexander's Personal Website (white + warm surface + deep teal #16624f).
"""

from __future__ import annotations

from datetime import datetime
import html
import math
import streamlit as st

from src.charts import (
    GENRE_RANKING_METRICS,
    SCATTER_COLOR_OPTIONS,
    SCATTER_NUMERIC_METRICS,
    SCATTER_PRESETS,
    SCATTER_SIZE_OPTIONS,
    STUDIO_COMPARISON_METRICS,
    STUDIO_TIER_COLORS,
    build_genre_bubble_matrix_figure,
    build_genre_ranking_figure,
    build_scatter_figure,
    build_studio_comparison_figure,
    detect_matching_preset,
)
from src.sql_queries import (
    SORT_COLUMNS,
    GameFilterParams,
    get_filter_metadata,
    query_games_explorer,
    query_genre_landscape,
    query_kpi_summary,
    query_studio_tier_comparison,
)

# st.set_page_config must be the very first Streamlit command called in the script.
# layout="wide" lets the dashboard use the full browser width for tables and charts
# rather than capping the page to a narrow center column.
st.set_page_config(
    page_title="Steam Game Explorer | Portfolio Dashboard",
    page_icon="🎮",
    layout="wide",
    initial_sidebar_state="expanded",
)


def inject_design_system_css() -> None:
    """
    Apply custom CSS using the exact design tokens (:root variables) from
    Alexander's Personal-Website repository.
    All text/background combinations meet WCAG AA/AAA contrast (>= 5.80:1).
    """
    st.markdown(
        """
        <style>
        :root {
            --color-bg: #ffffff;
            --color-surface: #f7f7f5;
            --color-media: #e9e9e5;
            --color-text: #17181a;
            --color-text-soft: #34363a;
            --color-text-muted: #5e6165;
            --color-border: #e4e4e0;
            --color-accent: #16624f;
            --color-accent-strong: #0f4a3b;
            --color-accent-ink: #ffffff;
            --radius-sm: 8px;
            --radius-card: 20px;
            --font-body: "Space Grotesk", system-ui, -apple-system, "Segoe UI", Roboto, sans-serif;
            --font-mono: "JetBrains Mono", ui-monospace, "SF Mono", Menlo, Consolas, monospace;
        }

        /* Tighten top padding so the header sits comfortably near the top of the viewport */
        .block-container {
            padding-top: 2rem !important;
            padding-bottom: 3rem !important;
            max-width: 78rem !important;
        }

        h1, h2, h3, h4 {
            font-family: var(--font-body) !important;
            letter-spacing: -0.03em !important;
            color: var(--color-text) !important;
        }

        /* Header bar with title and portfolio links */
        .portfolio-header {
            display: flex;
            flex-wrap: wrap;
            justify-content: space-between;
            align-items: flex-end;
            gap: 1rem;
            padding-bottom: 1.25rem;
            margin-bottom: 1.25rem;
            border-bottom: 1px solid var(--color-border);
        }

        .portfolio-header__title {
            font-size: clamp(1.75rem, 3.5vw, 2.4rem);
            font-weight: 700;
            letter-spacing: -0.03em;
            color: var(--color-text);
            margin: 0 0 0.35rem 0;
            line-height: 1.15;
        }

        .portfolio-header__subtitle {
            font-size: 1rem;
            color: var(--color-text-muted);
            margin: 0;
            max-width: 46rem;
        }

        .data-freshness-box {
            display: inline-flex;
            flex-wrap: wrap;
            align-items: center;
            gap: 0.45rem;
            margin-top: 0.7rem;
            padding: 0.34rem 0.72rem;
            background-color: var(--color-surface);
            border: 1px solid var(--color-border);
            border-radius: var(--radius-sm);
            font-family: var(--font-mono);
            font-size: 0.78rem;
            color: var(--color-text-soft);
        }

        .data-freshness-box__dot {
            width: 0.48rem;
            height: 0.48rem;
            border-radius: 999px;
            background-color: var(--color-accent);
            display: inline-block;
            flex-shrink: 0;
        }

        .data-freshness-box__sep {
            color: var(--color-text-muted);
        }

        .portfolio-header__links {
            display: flex;
            gap: 0.6rem;
            flex-wrap: wrap;
        }

        .portfolio-btn {
            display: inline-block;
            padding: 0.45rem 0.9rem;
            border-radius: var(--radius-sm);
            font-size: 0.875rem;
            font-weight: 500;
            text-decoration: none !important;
            transition: background-color 120ms ease, border-color 120ms ease;
        }

        .portfolio-btn--primary {
            background-color: var(--color-accent);
            color: var(--color-accent-ink) !important;
            border: 1px solid var(--color-accent);
        }

        .portfolio-btn--primary:hover {
            background-color: var(--color-accent-strong);
            border-color: var(--color-accent-strong);
        }

        .portfolio-btn--secondary {
            background-color: var(--color-surface);
            color: var(--color-text) !important;
            border: 1px solid var(--color-border);
        }

        .portfolio-btn--secondary:hover {
            border-color: var(--color-accent);
            color: var(--color-accent) !important;
        }

        /* KPI Summary Cards */
        .kpi-grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(11rem, 1fr));
            gap: 0.85rem;
            margin-bottom: 1rem;
        }

        .kpi-card {
            background-color: var(--color-surface);
            border: 1px solid var(--color-border);
            border-radius: var(--radius-sm);
            padding: 0.9rem 1.1rem;
        }

        .kpi-card__label {
            font-size: 0.8rem;
            font-weight: 500;
            color: var(--color-text-muted);
            text-transform: uppercase;
            letter-spacing: 0.04em;
            margin-bottom: 0.25rem;
        }

        .kpi-card__value {
            font-family: var(--font-mono);
            font-size: 1.45rem;
            font-weight: 700;
            color: var(--color-text);
            line-height: 1.2;
        }

        .kpi-card__sub {
            font-size: 0.8rem;
            color: var(--color-text-muted);
            margin-top: 0.2rem;
        }

        /* Explorer Table Header & Row Styling */
        .table-header-label {
            font-size: 0.75rem;
            font-weight: 700;
            text-transform: uppercase;
            letter-spacing: 0.05em;
            color: var(--color-text-muted);
            padding: 0.35rem 0;
        }

        .row-thumb {
            width: 100%;
            max-width: 120px;
            aspect-ratio: 460 / 215;
            object-fit: cover;
            border-radius: 6px;
            background-color: var(--color-media);
            border: 1px solid var(--color-border);
            display: block;
        }

        .row-title {
            font-weight: 600;
            font-size: 0.95rem;
            color: var(--color-text);
            line-height: 1.25;
            margin-bottom: 0.15rem;
        }

        .row-sub {
            font-size: 0.78rem;
            color: var(--color-text-muted);
            font-family: var(--font-mono);
        }

        .row-mono {
            font-family: var(--font-mono);
            font-size: 0.86rem;
            color: var(--color-text-soft);
        }

        .row-score-high {
            font-family: var(--font-mono);
            font-size: 0.86rem;
            font-weight: 700;
            color: var(--color-accent);
        }

        .row-divider {
            border: 0;
            border-top: 1px solid var(--color-border);
            margin: 0.35rem 0 0.45rem 0;
        }

        .pill {
            display: inline-block;
            font-family: var(--font-mono);
            font-size: 0.74rem;
            padding: 0.14rem 0.5rem;
            border-radius: var(--radius-sm);
            border: 1px solid var(--color-border);
            background-color: var(--color-surface);
            color: var(--color-text-soft);
            white-space: nowrap;
        }

        .pill--accent {
            background-color: var(--color-accent);
            color: var(--color-accent-ink);
            border-color: var(--color-accent);
            font-weight: 500;
        }

        .pill--muted {
            color: var(--color-text-muted);
            background-color: var(--color-bg);
        }

        /* Modal detail card media & stats */
        .modal-cover {
            width: 100%;
            aspect-ratio: 460 / 215;
            background-color: var(--color-media);
            border-radius: 14px;
            overflow: hidden;
            border: 1px solid var(--color-border);
            margin-bottom: 1rem;
        }

        .modal-cover img {
            width: 100%;
            height: 100%;
            object-fit: cover;
            display: block;
        }

        .modal-meta {
            font-size: 0.9rem;
            color: var(--color-text-muted);
            margin-bottom: 0.75rem;
        }

        .modal-desc {
            font-size: 0.96rem;
            color: var(--color-text-soft);
            line-height: 1.55;
            margin: 0.75rem 0 1rem 0;
        }

        .badge-row {
            display: flex;
            flex-wrap: wrap;
            gap: 0.45rem;
            margin-bottom: 0.5rem;
        }

        .modal-stats-grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(8.5rem, 1fr));
            gap: 0.65rem;
            margin: 1rem 0 1.25rem 0;
        }

        .modal-stat-box {
            background-color: var(--color-surface);
            border: 1px solid var(--color-border);
            border-radius: var(--radius-sm);
            padding: 0.65rem 0.8rem;
        }

        .modal-stat-box__label {
            font-size: 0.72rem;
            text-transform: uppercase;
            letter-spacing: 0.04em;
            color: var(--color-text-muted);
            margin-bottom: 0.15rem;
        }

        .modal-stat-box__val {
            font-family: var(--font-mono);
            font-size: 1rem;
            font-weight: 700;
            color: var(--color-text);
        }

        /* Tab 2 Scatter Story Strip */
        .scatter-story-card {
            background-color: var(--color-surface);
            border: 1px solid var(--color-border);
            border-radius: var(--radius-sm);
            padding: 0.75rem 1rem;
            margin: 0.35rem 0 0.75rem 0;
            display: flex;
            flex-wrap: wrap;
            justify-content: space-between;
            align-items: center;
            gap: 0.75rem;
        }

        .scatter-story-card__title {
            font-weight: 600;
            font-size: 0.98rem;
            color: var(--color-text);
            margin: 0 0 0.15rem 0;
        }

        .scatter-story-card__sub {
            font-size: 0.85rem;
            color: var(--color-text-muted);
            margin: 0;
        }

        .scatter-chip-row {
            display: flex;
            flex-wrap: wrap;
            gap: 0.45rem;
        }

        .scatter-chip {
            display: inline-block;
            font-family: var(--font-mono);
            font-size: 0.78rem;
            font-weight: 500;
            padding: 0.22rem 0.6rem;
            border-radius: var(--radius-sm);
            background-color: var(--color-bg);
            border: 1px solid var(--color-border);
            color: var(--color-text-soft);
            white-space: nowrap;
        }

        /* Tab 3 Genre & Studio Landscape */
        .landscape-section-title {
            font-family: var(--font-body);
            font-size: 1.12rem;
            font-weight: 700;
            letter-spacing: -0.02em;
            color: var(--color-text);
            margin: 0.2rem 0 0.15rem 0;
        }

        .landscape-section-sub {
            font-size: 0.86rem;
            color: var(--color-text-muted);
            margin: 0 0 0.75rem 0;
        }

        .studio-grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(14rem, 1fr));
            gap: 0.85rem;
            margin: 0.35rem 0 1rem 0;
        }

        .studio-card {
            background-color: var(--color-surface);
            border: 1px solid var(--color-border);
            border-top-width: 4px;
            border-radius: var(--radius-sm);
            padding: 0.95rem 1.05rem;
        }

        .studio-card__header {
            display: flex;
            justify-content: space-between;
            align-items: baseline;
            gap: 0.5rem;
            margin-bottom: 0.65rem;
            padding-bottom: 0.5rem;
            border-bottom: 1px solid var(--color-border);
        }

        .studio-card__tier {
            font-family: var(--font-body);
            font-size: 1.05rem;
            font-weight: 700;
            color: var(--color-text);
            display: inline-flex;
            align-items: center;
            gap: 0.45rem;
        }

        .studio-card__dot {
            width: 0.6rem;
            height: 0.6rem;
            border-radius: 999px;
            display: inline-block;
            flex-shrink: 0;
        }

        .studio-card__share {
            font-family: var(--font-mono);
            font-size: 0.78rem;
            color: var(--color-text-muted);
        }

        .studio-stat-row {
            display: flex;
            justify-content: space-between;
            align-items: baseline;
            padding: 0.22rem 0;
            font-size: 0.85rem;
        }

        .studio-stat-row__label {
            color: var(--color-text-muted);
        }

        .studio-stat-row__val {
            font-family: var(--font-mono);
            font-weight: 600;
            color: var(--color-text);
        }

        @media (prefers-reduced-motion: reduce) {
            *, *::before, *::after {
                transition-duration: 0.01ms !important;
                animation-duration: 0.01ms !important;
            }
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


@st.cache_data(show_spinner=False)
def load_metadata() -> dict:
    """
    Cache filter metadata (distinct genres, studio tiers, modes, year bounds) in memory
    so we don't re-query static dropdown options on every user click.
    """
    return get_filter_metadata()


def _filters_to_cache_key(filters: GameFilterParams) -> tuple:
    """Convert mutable GameFilterParams lists into a hashable cache key for @st.cache_data."""
    return (
        tuple(filters.studio_tiers),
        filters.indie_mode,
        tuple(filters.genres),
        tuple(filters.player_modes),
        filters.max_price,
        filters.free_only,
        filters.min_playtime_hours,
        filters.max_playtime_hours,
        tuple(filters.playtime_tiers),
        filters.min_review_score_pct,
        filters.min_total_reviews,
        filters.min_metacritic,
        filters.release_year_range,
        filters.search_query,
    )


def _filters_from_cache_key(key: tuple) -> GameFilterParams:
    """Reconstruct GameFilterParams from its immutable cache key."""
    return GameFilterParams(
        studio_tiers=list(key[0]),
        indie_mode=key[1],
        genres=list(key[2]),
        player_modes=list(key[3]),
        max_price=key[4],
        free_only=key[5],
        min_playtime_hours=key[6],
        max_playtime_hours=key[7],
        playtime_tiers=list(key[8]),
        min_review_score_pct=key[9],
        min_total_reviews=key[10],
        min_metacritic=key[11],
        release_year_range=key[12],
        search_query=key[13],
    )


@st.cache_data(show_spinner=False, max_entries=32, ttl=3600)
def cached_kpi_summary(filter_key: tuple) -> tuple[dict, str]:
    """Cached wrapper for query_kpi_summary to avoid redundant SQLite reads on UI interactions."""
    return query_kpi_summary(_filters_from_cache_key(filter_key))


@st.cache_data(show_spinner=False, max_entries=8, ttl=3600)
def cached_games_explorer(filter_key: tuple, sort_by: str):
    """Cached wrapper for query_games_explorer so modal/tab/preset clicks are instant."""
    return query_games_explorer(_filters_from_cache_key(filter_key), sort_by=sort_by, limit=None)


@st.cache_data(show_spinner=False, max_entries=32, ttl=3600)
def cached_genre_landscape(filter_key: tuple):
    """Cached wrapper for Phase 5 genre SQL aggregation."""
    return query_genre_landscape(_filters_from_cache_key(filter_key))


@st.cache_data(show_spinner=False, max_entries=32, ttl=3600)
def cached_studio_tier_comparison(filter_key: tuple):
    """Cached wrapper for Phase 5 studio tier SQL aggregation."""
    return query_studio_tier_comparison(_filters_from_cache_key(filter_key))


def format_price_display(price_val: object, is_free: int) -> tuple[str, str]:
    """
    Format a game's price into (display_text, status_kind):
      - ('Free', 'free') for confirmed Free-to-Play titles
      - ('$19.99', 'paid') for active paid titles
      - ('N/A', 'delisted') for delisted/replaced editions with NULL price
    """
    if int(is_free or 0) == 1:
        return "Free", "free"
    if price_val is None or (isinstance(price_val, float) and math.isnan(price_val)):
        return "N/A", "delisted"
    return f"${float(price_val):.2f}", "paid"


def init_scatter_state() -> None:
    """Ensure Tab 2 scatter plot and unified modal session state keys exist."""
    if "scatter_x" not in st.session_state:
        default_spec = SCATTER_PRESETS["playtime_vs_score"]
        st.session_state["scatter_x"] = default_spec["x"]
        st.session_state["scatter_y"] = default_spec["y"]
        st.session_state["scatter_color"] = default_spec["color"]
        st.session_state["scatter_size"] = default_spec["size"] or "__none__"
        st.session_state["scatter_log_x"] = default_spec["log_x"]
        st.session_state["scatter_log_y"] = default_spec["log_y"]
    if "scatter_max_points" not in st.session_state:
        st.session_state["scatter_max_points"] = 1500
    if "scatter_show_all" not in st.session_state:
        st.session_state["scatter_show_all"] = False
    if "scatter_show_guides" not in st.session_state:
        st.session_state["scatter_show_guides"] = True
    if "explorer_last_selected_app_id" not in st.session_state:
        st.session_state["explorer_last_selected_app_id"] = None
    if "scatter_last_selected_app_id" not in st.session_state:
        st.session_state["scatter_last_selected_app_id"] = None


def apply_scatter_preset(preset_key: str) -> None:
    """Callback for the 4 preset story buttons to sync scatter controls atomically."""
    spec = SCATTER_PRESETS[preset_key]
    st.session_state["scatter_x"] = spec["x"]
    st.session_state["scatter_y"] = spec["y"]
    st.session_state["scatter_color"] = spec["color"]
    st.session_state["scatter_size"] = spec["size"] or "__none__"
    st.session_state["scatter_log_x"] = spec["log_x"]
    st.session_state["scatter_log_y"] = spec["log_y"]
    st.session_state["scatter_show_guides"] = True


def reset_all_filters() -> None:
    """Callback for the 'Reset Filters' button to restore default session state."""
    st.session_state["f_search"] = ""
    st.session_state["f_studio_tiers"] = ["Indie", "AA", "AAA"]
    st.session_state["f_genres"] = []
    st.session_state["f_modes"] = []
    st.session_state["f_free_only"] = False
    st.session_state["f_max_price"] = 70.0
    st.session_state["f_playtime"] = (0.0, 200.0)
    st.session_state["f_min_score"] = 0
    st.session_state["f_sort_by"] = "Best Rated (Wilson Score)"
    st.session_state["explorer_last_selected_app_id"] = None
    st.session_state["scatter_last_selected_app_id"] = None


def render_sidebar(meta: dict) -> tuple[GameFilterParams, str]:
    """
    Render the 6 focused sidebar filter controls and return the structured
    GameFilterParams dataclass + selected sort order.
    """
    st.sidebar.markdown("### 🎯 Filter Games")
    st.sidebar.caption(
        f"Filtering **{meta['total_games']:,}** Steam games "
        "(minimum 10 min avg playtime; shovelware & utilities excluded)."
    )

    st.sidebar.button(
        "↺ Reset All Filters",
        on_click=reset_all_filters,
        width="stretch",
    )

    # 1. Search by Game Title or Developer
    search_query = st.sidebar.text_input(
        "1. Search Title or Developer",
        value=st.session_state.get("f_search", ""),
        placeholder="e.g. Stardew Valley, Hades, Valve...",
        key="f_search",
    )

    # 2. Studio Tier classifier (Indie / AA / AAA)
    studio_tiers = st.sidebar.multiselect(
        "2. Studio Tier (Indie / AA / AAA)",
        options=meta["studio_tiers"],
        default=st.session_state.get("f_studio_tiers", ["Indie", "AA", "AAA"]),
        key="f_studio_tiers",
        help="Filter by Indie studios, AA (mid-tier publishers), or AAA (major publishers/blockbusters).",
    )

    # 3. Gameplay Genre
    genres = st.sidebar.multiselect(
        "3. Gameplay Genre",
        options=meta["genres"],
        default=st.session_state.get("f_genres", []),
        placeholder="All gameplay genres",
        key="f_genres",
    )

    # 4. Player Mode (Single-player, Co-op, PvP, Controller support, etc.)
    priority_modes = [
        "Single-player",
        "Multi-player",
        "Co-op",
        "Online Co-op",
        "Shared/Split Screen Co-op",
        "PvP",
        "Online PvP",
        "Full controller support",
        "Steam Workshop",
    ]
    available_modes = [m for m in priority_modes if m in meta["player_modes"]]
    player_modes = st.sidebar.multiselect(
        "4. Player Mode & Features",
        options=available_modes,
        default=st.session_state.get("f_modes", []),
        placeholder="Any player mode",
        key="f_modes",
    )

    # 5. Price & Free-to-Play
    st.sidebar.markdown("---")
    free_only = st.sidebar.checkbox(
        "Free-to-Play Games Only ($0)",
        value=st.session_state.get("f_free_only", False),
        key="f_free_only",
    )
    max_price_slider = st.sidebar.slider(
        "5. Max Price ($ USD)",
        min_value=0.0,
        max_value=70.0,
        value=float(st.session_state.get("f_max_price", 70.0)),
        step=5.0,
        disabled=free_only,
        key="f_max_price",
        help="Slide to 70 to include all games (including delisted editions with N/A price), or lower to set a strict budget.",
    )
    # If slider is at max (70.0), don't cap rare collector's editions or hide N/A delisted games
    effective_max_price = None if max_price_slider >= 70.0 else max_price_slider

    # 6. Playtime & Minimum Review Score
    playtime_range = st.sidebar.slider(
        "6a. Average Playtime (Hours)",
        min_value=0.0,
        max_value=200.0,
        value=st.session_state.get("f_playtime", (0.0, 200.0)),
        step=5.0,
        key="f_playtime",
        help="Filter by how long players spend in the game on average (200+ includes endless games).",
    )
    min_playtime = playtime_range[0]
    max_playtime = None if playtime_range[1] >= 200.0 else playtime_range[1]

    min_score = st.sidebar.slider(
        "6b. Minimum User Score (%)",
        min_value=0,
        max_value=95,
        value=int(st.session_state.get("f_min_score", 0)),
        step=5,
        key="f_min_score",
        help="70%+ = Mostly Positive, 80%+ = Very Positive, 95%+ = Overwhelmingly Positive. Note: Due to a limitation of the source dataset, some games are missing certain data (such as user review scores). Leaving this at 0% includes those games; raising it above 0% excludes games without a recorded user score.",
    )

    sort_by = st.sidebar.selectbox(
        "Sort Results By",
        options=list(SORT_COLUMNS.keys()),
        index=0,
        key="f_sort_by",
    )

    filters = GameFilterParams(
        studio_tiers=studio_tiers if len(studio_tiers) < 3 else [],
        genres=genres,
        player_modes=player_modes,
        max_price=effective_max_price,
        free_only=free_only,
        min_playtime_hours=min_playtime,
        max_playtime_hours=max_playtime,
        min_review_score_pct=float(min_score),
        search_query=search_query,
    )

    # Edge case: if the user explicitly deselects all 3 studio tiers, return 0 matches
    if len(studio_tiers) == 0:
        filters.studio_tiers = ["__NONE__"]

    return filters, sort_by


def _format_iso_date(iso_str: str, out_fmt: str = "%d %b %Y") -> str:
    """Format an ISO YYYY-MM-DD date string cleanly for display."""
    if not iso_str:
        return "Unknown"
    try:
        return datetime.strptime(iso_str[:10], "%Y-%m-%d").strftime(out_fmt).lstrip("0")
    except ValueError:
        return iso_str


def render_header_and_kpis(kpi: dict, meta: dict, executed_sql: str) -> None:
    """Render the portfolio header, dataset freshness box, 5 KPI summary cards, and Live SQL drawer."""
    total_catalog = int(meta["total_games"])
    refreshed_label = html.escape(_format_iso_date(meta.get("dataset_refreshed_at", ""), "%d %b %Y"))
    latest_release_raw = meta.get("latest_release_date", "")
    latest_release_label = html.escape(_format_iso_date(latest_release_raw, "%b %Y")) if latest_release_raw else ""
    coverage_fragment = (
        f'<span class="data-freshness-box__sep">·</span>'
        f"<span>Releases through <strong>{latest_release_label}</strong></span>"
        if latest_release_label
        else ""
    )

    st.markdown(
        f'<header class="portfolio-header">'
        f"<div>"
        f'<h1 class="portfolio-header__title">Steam Video Game Explorer</h1>'
        f'<p class="portfolio-header__subtitle">'
        f"Interactive SQL &amp; Python analytics dashboard exploring player reception, "
        f"playtime engagement, pricing value, and Indie vs. AA/AAA studio trends."
        f"</p>"
        f'<div class="data-freshness-box" title="Static SQLite snapshot built from FronkonGames/steam-games-dataset">'
        f'<span class="data-freshness-box__dot"></span>'
        f"<span>Dataset last refreshed: <strong>{refreshed_label}</strong></span>"
        f"{coverage_fragment}"
        f'<span class="data-freshness-box__sep">·</span>'
        f"<span><strong>{total_catalog:,}</strong> curated games</span>"
        f"</div>"
        f"</div>"
        f'<div class="portfolio-header__links">'
        f'<a class="portfolio-btn portfolio-btn--primary" '
        f'href="https://github.com/MrMusselwhite/video_game_dashboard" '
        f'target="_blank" rel="noopener noreferrer">GitHub Repository ↗</a>'
        f'<a class="portfolio-btn portfolio-btn--secondary" '
        f'href="https://mrmusselwhite.github.io/Alexander-Musselwhite-Portfolio--Public/blog/steam-game-explorer.html" '
        f'target="_blank" rel="noopener noreferrer">Blog Post ↗</a>'
        f'<a class="portfolio-btn portfolio-btn--secondary" '
        f'href="https://github.com/MrMusselwhite" '
        f'target="_blank" rel="noopener noreferrer">GitHub Portfolio Profile ↗</a>'
        f"</div>"
        f"</header>",
        unsafe_allow_html=True,
    )

    matching = int(kpi.get("matching_games") or 0)
    pct_of_catalog = (matching / total_catalog * 100.0) if total_catalog else 0.0
    indie_share = kpi.get("indie_share_pct")
    avg_score = kpi.get("avg_review_score_pct")
    avg_playtime = kpi.get("avg_playtime_hours")
    avg_price = kpi.get("avg_price")
    avg_meta = kpi.get("avg_metacritic_score")

    st.markdown(
        f"""
        <section class="kpi-grid" aria-label="Filtered Summary Metrics">
            <div class="kpi-card">
                <div class="kpi-card__label">Matching Games</div>
                <div class="kpi-card__value">{matching:,}</div>
                <div class="kpi-card__sub">{pct_of_catalog:.1f}% of curated catalog</div>
            </div>
            <div class="kpi-card">
                <div class="kpi-card__label">Indie Share</div>
                <div class="kpi-card__value">{f"{indie_share:.1f}%" if indie_share is not None else "—"}</div>
                <div class="kpi-card__sub">Self-published &amp; Indie studios</div>
            </div>
            <div class="kpi-card">
                <div class="kpi-card__label">Avg User Score</div>
                <div class="kpi-card__value">{f"{avg_score:.1f}%" if avg_score is not None else "—"}</div>
                <div class="kpi-card__sub">Metacritic Avg: {f"{avg_meta:.0f}" if avg_meta is not None else "N/A"}</div>
            </div>
            <div class="kpi-card">
                <div class="kpi-card__label">Avg Playtime</div>
                <div class="kpi-card__value">{f"{avg_playtime:.1f}h" if avg_playtime is not None else "—"}</div>
                <div class="kpi-card__sub">Recorded Steam average</div>
            </div>
            <div class="kpi-card">
                <div class="kpi-card__label">Avg Price</div>
                <div class="kpi-card__value">{f"${avg_price:.2f}" if avg_price is not None else "—"}</div>
                <div class="kpi-card__sub">Active USD store prices</div>
            </div>
        </section>
        """,
        unsafe_allow_html=True,
    )

    with st.expander("🔍 View Live SQL Query (Generated by Current Filters)", expanded=False):
        st.caption(
            "Every filter change executes a parameterized read-only SQLite query (`?mode=ro`). "
            "Below is the formatted SQL query powering the current page:"
        )
        st.code(executed_sql, language="sql")


@st.dialog("Game Details", width="large")
def open_game_detail_modal(game_row: dict) -> None:
    """
    Modal popup triggered ONLY when a visitor clicks 'View more' on a specific game row.
    Keeping this inside @st.dialog ensures nothing pops up on initial page load and
    visitors never lose their scroll position when inspecting games further down the list.
    """
    title = html.escape(str(game_row["name"]))
    dev = html.escape(str(game_row["developers"] or "Unknown"))
    pub = html.escape(str(game_row["publishers"] or "Unknown"))
    desc = html.escape(
        str(game_row["short_description"] or "No description provided on Steam.")
    )
    studio_tier = html.escape(str(game_row["studio_tier"]))
    genres_str = html.escape(str(game_row["genres_str"]))
    modes_str = html.escape(str(game_row["player_modes_str"]))
    rating_tier = html.escape(str(game_row["steam_rating_tier"]))
    img_url = html.escape(str(game_row["header_image"]))
    app_id = int(game_row["app_id"])
    year = int(game_row["release_year"])

    price_text, price_kind = format_price_display(game_row["price"], game_row["is_free"])
    if price_kind == "delisted":
        price_display = "N/A (Delisted)"
    elif price_kind == "free":
        price_display = "Free to Play"
    else:
        price_display = price_text

    raw_score = game_row["review_score_pct"]
    score_is_valid = raw_score is not None and not (isinstance(raw_score, float) and math.isnan(raw_score))
    rating_badge = (
        f"{rating_tier} ({float(raw_score):.1f}%)"
        if score_is_valid
        else rating_tier
    )
    total_rev = int(game_row["total_reviews"])
    playtime_hrs = float(game_row["avg_playtime_hours"])
    peak_ccu = int(game_row["peak_ccu"])
    meta_val = game_row["metacritic_score"]
    meta_str = (
        f"{int(meta_val)} / 100"
        if meta_val is not None and not (isinstance(meta_val, float) and math.isnan(meta_val))
        else "—"
    )
    hpd_val = game_row["hours_per_dollar"]
    hpd_str = (
        f"{float(hpd_val):.1f} hrs/$"
        if hpd_val is not None and not (isinstance(hpd_val, float) and math.isnan(hpd_val))
        else "—"
    )

    st.markdown(
        f"""
        <div class="modal-cover">
            <img src="{img_url}" alt="Cover art for {title}" width="460" height="215" />
        </div>
        <h2 style="margin: 0 0 0.25rem 0;">{title} ({year})</h2>
        <div class="modal-meta">
            Developer: <strong>{dev}</strong> &nbsp;|&nbsp; Publisher: <strong>{pub}</strong>
        </div>
        <div class="badge-row">
            <span class="pill pill--accent">Studio: {studio_tier}</span>
            <span class="pill">{rating_badge}</span>
            <span class="pill">{genres_str}</span>
            <span class="pill">{modes_str}</span>
        </div>
        <p class="modal-desc">{desc}</p>
        <div class="modal-stats-grid">
            <div class="modal-stat-box">
                <div class="modal-stat-box__label">Price</div>
                <div class="modal-stat-box__val">{price_display}</div>
            </div>
            <div class="modal-stat-box">
                <div class="modal-stat-box__label">User Reviews</div>
                <div class="modal-stat-box__val">{total_rev:,}</div>
            </div>
            <div class="modal-stat-box">
                <div class="modal-stat-box__label">Avg Playtime</div>
                <div class="modal-stat-box__val">{playtime_hrs:.1f} hrs</div>
            </div>
            <div class="modal-stat-box">
                <div class="modal-stat-box__label">Peak Players</div>
                <div class="modal-stat-box__val">{peak_ccu:,}</div>
            </div>
            <div class="modal-stat-box">
                <div class="modal-stat-box__label">Metacritic</div>
                <div class="modal-stat-box__val">{meta_str}</div>
            </div>
            <div class="modal-stat-box">
                <div class="modal-stat-box__label">Value</div>
                <div class="modal-stat-box__val">{hpd_str}</div>
            </div>
        </div>
        <a class="portfolio-btn portfolio-btn--primary"
           href="https://store.steampowered.com/app/{app_id}"
           target="_blank" rel="noopener noreferrer">
           Open on Steam Store ↗
        </a>
        """,
        unsafe_allow_html=True,
    )


def render_game_explorer_tab(
    games_df,
) -> dict | None:
    """
    Render Tab 1: 'Game Explorer' using Streamlit's virtualized st.dataframe so:
      - ALL matching games are smoothly scrollable (no 50-row cap)
      - Every column header is clickable to sort ascending/descending
      - Mini Steam cover thumbnails appear in the first column
      - Nothing pops up on initial load; selecting any row returns the game dict
        for the unified modal gate in main(), and a 'View more' button appears
        above the table to re-open the selected game anytime.
    """
    if games_df.empty:
        st.warning(
            "No games matched your current filter combination. "
            "Try broadening your price, playtime, or genre filters in the sidebar."
        )
        return None

    # Check if the user has selected a row in the table
    selected_idx: int | None = None
    table_state = st.session_state.get("explorer_table")
    if table_state and "selection" in table_state:
        rows = table_state["selection"].get("rows", [])
        if rows and 0 <= rows[0] < len(games_df):
            selected_idx = rows[0]

    modal_game: dict | None = None

    # Top bar: row count + contextual 'View more' button when a row is selected
    bar_left, bar_right = st.columns([3, 1.3], vertical_alignment="center")
    if selected_idx is not None:
        selected_game = games_df.iloc[selected_idx].to_dict()
        selected_app_id = int(selected_game["app_id"])
        selected_title = str(selected_game["name"])

        with bar_left:
            st.caption(
                f"Showing all **{len(games_df):,}** matching games · "
                f"Selected: **{selected_title}**"
            )
        with bar_right:
            reopen_clicked = st.button(
                "🔍 View more details",
                key="reopen_selected_game_modal",
                type="primary",
                width="stretch",
            )

        # Open the modal automatically when a NEW row is selected, or when 'View more details' is clicked.
        # Tracking explorer_last_selected_app_id independently prevents cross-tab modal conflicts.
        if reopen_clicked or st.session_state.get("explorer_last_selected_app_id") != selected_app_id:
            st.session_state["explorer_last_selected_app_id"] = selected_app_id
            modal_game = selected_game
    else:
        st.session_state["explorer_last_selected_app_id"] = None
        with bar_left:
            st.caption(
                f"Showing all **{len(games_df):,}** matching games · "
                "Click any column header to sort · Select any row to open full game details."
            )

    # Build table DataFrame with numeric types preserved so column-header sorting works accurately
    display_df = games_df[
        [
            "header_image",
            "name",
            "studio_tier",
            "primary_genre",
            "review_score_pct",
            "metacritic_score",
            "avg_playtime_hours",
            "price",
            "total_reviews",
            "peak_ccu",
            "release_year",
        ]
    ].copy()
    display_df["steam_url"] = (
        "https://store.steampowered.com/app/" + games_df["app_id"].astype(str)
    )

    st.dataframe(
        display_df,
        key="explorer_table",
        on_select="rerun",
        selection_mode="single-row",
        width="stretch",
        hide_index=True,
        height=620,
        row_height=54,
        placeholder="—",
        column_config={
            "header_image": st.column_config.ImageColumn(
                "Cover",
                help="Official Steam store cover image",
                width="small",
            ),
            "name": st.column_config.TextColumn(
                "Game Title",
                width="medium",
            ),
            "studio_tier": st.column_config.TextColumn(
                "Studio",
                help="Indie, AA (Mid-Tier), or AAA (Major Studio)",
                width="small",
            ),
            "primary_genre": st.column_config.TextColumn(
                "Genre",
                width="small",
            ),
            "review_score_pct": st.column_config.ProgressColumn(
                "User Score",
                help="Percentage of positive Steam user reviews (— if missing in the source dataset)",
                format="%.1f%%",
                min_value=0,
                max_value=100,
            ),
            "metacritic_score": st.column_config.NumberColumn(
                "Metacritic",
                help="Critic score out of 100 (— if no Metacritic score)",
                format="%d",
            ),
            "avg_playtime_hours": st.column_config.NumberColumn(
                "Avg Playtime",
                help="Average recorded Steam playtime in hours",
                format="%.1f hrs",
            ),
            "price": st.column_config.NumberColumn(
                "Price",
                help="$0.00 = Free to Play · — = Delisted / Unavailable on Steam",
                format="$%.2f",
            ),
            "total_reviews": st.column_config.NumberColumn(
                "Total Reviews",
                format="%d",
            ),
            "peak_ccu": st.column_config.NumberColumn(
                "Peak Players",
                help="Peak concurrent players (CCU)",
                format="%d",
            ),
            "release_year": st.column_config.NumberColumn(
                "Year",
                format="%d",
            ),
            "steam_url": st.column_config.LinkColumn(
                "Steam",
                display_text="Store ↗",
                width="small",
            ),
        },
    )

    return modal_game


def render_scatter_tab(
    games_df,
    sort_by: str,
) -> dict | None:
    """
    Render Tab 2: 'Value vs. Reception Scatter' with:
      - 4 one-click User Score preset story buttons
      - Collapsible 'Customize Axes & Display' controls (X/Y, Color, Size, Log scale, WebGL density)
      - Dynamic story summary strip & analytical reference guides
      - Click-any-point Game Details modal synced cleanly with Tab 1
    """
    if games_df.empty:
        st.warning(
            "No games matched your current filter combination. "
            "Try broadening your price, playtime, or genre filters in the sidebar."
        )
        return None

    # Resolve currently active preset (None if visitor customized axes/encoding)
    raw_size_val = st.session_state["scatter_size"]
    effective_size_col = None if raw_size_val == "__none__" else raw_size_val
    active_preset_key = detect_matching_preset(
        x_col=st.session_state["scatter_x"],
        y_col=st.session_state["scatter_y"],
        color_col=st.session_state["scatter_color"],
        size_col=effective_size_col,
        log_x=bool(st.session_state["scatter_log_x"]),
        log_y=bool(st.session_state["scatter_log_y"]),
    )

    # 1. Four Preset Story Buttons
    preset_cols = st.columns(len(SCATTER_PRESETS), gap="small")
    for col, (preset_key, spec) in zip(preset_cols, SCATTER_PRESETS.items()):
        with col:
            st.button(
                spec["button_label"],
                key=f"preset_btn_{preset_key}",
                type="primary" if active_preset_key == preset_key else "secondary",
                on_click=apply_scatter_preset,
                args=(preset_key,),
                width="stretch",
            )

    # 2. Collapsible Custom Axes & Display Expander (collapsed by default)
    numeric_keys = list(SCATTER_NUMERIC_METRICS.keys())
    color_keys = list(SCATTER_COLOR_OPTIONS.keys())
    size_widget_keys = [
        "__none__" if k is None else k for k in SCATTER_SIZE_OPTIONS.keys()
    ]
    size_label_map = {
        ("__none__" if k is None else k): label
        for k, label in SCATTER_SIZE_OPTIONS.items()
    }

    with st.expander("⚙️ Customize Axes & Display", expanded=False):
        c1, c2, c3, c4 = st.columns(4)
        with c1:
            st.selectbox(
                "X-Axis",
                options=numeric_keys,
                format_func=lambda k: SCATTER_NUMERIC_METRICS[k]["label"],
                key="scatter_x",
            )
        with c2:
            st.selectbox(
                "Y-Axis",
                options=numeric_keys,
                format_func=lambda k: SCATTER_NUMERIC_METRICS[k]["label"],
                key="scatter_y",
            )
        with c3:
            st.selectbox(
                "Color By",
                options=color_keys,
                format_func=lambda k: SCATTER_COLOR_OPTIONS[k],
                key="scatter_color",
            )
        with c4:
            st.selectbox(
                "Bubble Size",
                options=size_widget_keys,
                format_func=lambda k: size_label_map[k],
                key="scatter_size",
            )

        t1, t2, t3, t4 = st.columns(4)
        with t1:
            st.checkbox("Log X-Axis", key="scatter_log_x")
        with t2:
            st.checkbox("Log Y-Axis", key="scatter_log_y")
        with t3:
            st.checkbox("Show Reference Guides", key="scatter_show_guides")
        with t4:
            st.checkbox(
                "Show All Matching (WebGL)",
                key="scatter_show_all",
                help="Render every matching game via WebGL instead of capping to the top N sorted games.",
            )

        st.slider(
            "Max Games Plotted (ordered by sidebar Sort Results By)",
            min_value=250,
            max_value=5000,
            step=250,
            disabled=bool(st.session_state["scatter_show_all"]),
            key="scatter_max_points",
            help="Limits plotted markers for clarity while preserving your active sort order. Toggle 'Show All Matching (WebGL)' above to remove the cap.",
        )

    # Re-read state after expander widgets in case the visitor customized controls on this rerun
    x_col = st.session_state["scatter_x"]
    y_col = st.session_state["scatter_y"]
    color_col = st.session_state["scatter_color"]
    size_col = (
        None
        if st.session_state["scatter_size"] == "__none__"
        else st.session_state["scatter_size"]
    )
    log_x = bool(st.session_state["scatter_log_x"])
    log_y = bool(st.session_state["scatter_log_y"])
    show_guides = bool(st.session_state["scatter_show_guides"])
    show_all = bool(st.session_state["scatter_show_all"])
    max_points = int(st.session_state["scatter_max_points"])

    active_preset_key = detect_matching_preset(
        x_col=x_col,
        y_col=y_col,
        color_col=color_col,
        size_col=size_col,
        log_x=log_x,
        log_y=log_y,
    )

    # 3. Build Plotly Figure
    result = build_scatter_figure(
        games_df=games_df,
        x_col=x_col,
        y_col=y_col,
        color_col=color_col,
        size_col=size_col,
        log_x=log_x,
        log_y=log_y,
        max_points=max_points,
        show_all=show_all,
        show_guides=show_guides,
        preset_key=active_preset_key,
    )

    if result.fig is None:
        reason_detail = f" ({result.exclusion_note})" if result.exclusion_note else ""
        st.info(
            f"No games in your current filter selection have valid values for "
            f"**{SCATTER_NUMERIC_METRICS[x_col]['label']}** vs. "
            f"**{SCATTER_NUMERIC_METRICS[y_col]['label']}**{reason_detail}. "
            "Try adjusting your sidebar filters, switching presets, or disabling log scale."
        )
        st.session_state["scatter_last_selected_app_id"] = None
        return None

    # 4. Dynamic Story Header & Insight Strip
    if active_preset_key in SCATTER_PRESETS:
        story_title = SCATTER_PRESETS[active_preset_key]["title"]
        story_sub = SCATTER_PRESETS[active_preset_key]["subtitle"]
    else:
        story_title = (
            f"{SCATTER_NUMERIC_METRICS[x_col]['label']} vs. "
            f"{SCATTER_NUMERIC_METRICS[y_col]['label']}"
        )
        story_sub = (
            f"Custom view colored by {SCATTER_COLOR_OPTIONS[color_col]} · "
            "Click any dot to open full Game Details."
        )

    chips_html = "".join(
        f'<span class="scatter-chip">{html.escape(chip)}</span>'
        for chip in result.summary_bullets
    )
    st.markdown(
        f"""
        <div class="scatter-story-card">
            <div>
                <div class="scatter-story-card__title">{html.escape(story_title)}</div>
                <p class="scatter-story-card__sub">{html.escape(story_sub)}</p>
            </div>
            <div class="scatter-chip-row">{chips_html}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # 5. Check Scatter Click Selection & Render Contextual Status Bar (matching Tab 1)
    selected_game: dict | None = None
    selected_app_id: int | None = None
    chart_state = st.session_state.get("scatter_chart")
    if chart_state and "selection" in chart_state:
        points = chart_state["selection"].get("points", [])
        if points:
            custom = points[0].get("customdata")
            if isinstance(custom, (list, tuple)) and len(custom) > 0:
                try:
                    clicked_id = int(custom[0])
                    matched = games_df.loc[games_df["app_id"] == clicked_id]
                    if not matched.empty:
                        selected_game = matched.iloc[0].to_dict()
                        selected_app_id = clicked_id
                except (TypeError, ValueError):
                    selected_game = None

    modal_game: dict | None = None
    if result.plotted_count < result.eligible_count:
        density_text = (
            f"Plotting top **{result.plotted_count:,}** of **{result.eligible_count:,}** "
            f"eligible games (sorted by *{sort_by}*)"
        )
    else:
        density_text = f"Plotting all **{result.plotted_count:,}** eligible games"
    if result.exclusion_note:
        density_text += f" · {result.exclusion_note}"

    bar_left, bar_right = st.columns([3, 1.3], vertical_alignment="center")
    if selected_game is not None and selected_app_id is not None:
        with bar_left:
            st.caption(
                f"{density_text} · Selected: **{selected_game['name']}**"
            )
        with bar_right:
            reopen_clicked = st.button(
                "🔍 View more details",
                key="reopen_scatter_game_modal",
                type="primary",
                width="stretch",
            )

        if reopen_clicked or st.session_state.get("scatter_last_selected_app_id") != selected_app_id:
            st.session_state["scatter_last_selected_app_id"] = selected_app_id
            modal_game = selected_game
    else:
        st.session_state["scatter_last_selected_app_id"] = None
        with bar_left:
            st.caption(
                f"{density_text} · Click any point for Game Details · Drag to zoom, double-click to reset."
            )

    # 6. Interactive WebGL Plotly Scatter Plot
    st.plotly_chart(
        result.fig,
        key="scatter_chart",
        on_select="rerun",
        selection_mode="points",
        width="stretch",
        theme=None,
        config={
            "displaylogo": False,
            "modeBarButtonsToRemove": ["lasso2d", "select2d", "autoScale2d"],
        },
    )

    return modal_game


def _fmt_opt(val: object, fmt: str, fallback: str = "—") -> str:
    """Safely format an optional numeric value that may be None or NaN."""
    if val is None or (isinstance(val, float) and math.isnan(val)):
        return fallback
    try:
        return fmt.format(float(val))
    except (TypeError, ValueError):
        return fallback


def render_landscape_tab(
    genre_df,
    genre_sql: str,
    studio_df,
    studio_sql: str,
) -> None:
    """
    Render Tab 3: 'Genre & Studio Landscape' with:
      - Horizontal Genre Ranking Bar Chart (metric-selectable)
      - Genre Bubble Matrix (Avg Playtime vs. Avg User Score, sized by Game Count)
      - Indie vs. AA vs. AAA Studio Comparison cards & chart
      - Live SQL expander exposing the underlying JOIN + GROUP BY queries
    """
    if genre_df.empty and studio_df.empty:
        st.warning(
            "No games matched your current filter combination. "
            "Try broadening your price, playtime, or genre filters in the sidebar."
        )
        return

    # 1. Genre Market Landscape (Ranking Bar + Bubble Matrix)
    with st.container(border=True):
        st.markdown(
            '<div class="landscape-section-title">Gameplay Genre Landscape</div>'
            '<p class="landscape-section-sub">'
            "Aggregated across Steam's normalized <code>game_genres</code> bridge table "
            "(minimum 5 matching games per genre). All charts react live to sidebar filters."
            "</p>",
            unsafe_allow_html=True,
        )

        if genre_df.empty:
            st.info(
                "Fewer than 5 matching games per genre under your current filters. "
                "Broaden your filters to view genre-level aggregations."
            )
        else:
            col_rank, col_matrix = st.columns([1.05, 1.15], gap="large")

            with col_rank:
                ranking_metric_keys = list(GENRE_RANKING_METRICS.keys())
                selected_genre_metric = st.selectbox(
                    "Rank Genres By",
                    options=ranking_metric_keys,
                    index=0,
                    format_func=lambda k: GENRE_RANKING_METRICS[k]["label"],
                    key="landscape_genre_metric",
                )
                rank_fig = build_genre_ranking_figure(genre_df, metric_col=selected_genre_metric)
                if rank_fig is None:
                    st.info(
                        f"No valid values available for **{GENRE_RANKING_METRICS[selected_genre_metric]['label']}** "
                        "under your current filters (e.g., Value hrs/$ requires paid games ≥ $1)."
                    )
                else:
                    st.plotly_chart(
                        rank_fig,
                        key="landscape_genre_bar",
                        width="stretch",
                        theme=None,
                        config={"displayModeBar": False},
                    )

            with col_matrix:
                st.markdown(
                    "<div style='font-size:0.875rem; font-weight:500; color:#34363a; "
                    "margin-bottom:0.35rem;'>Genre Bubble Matrix — Playtime vs. User Score</div>",
                    unsafe_allow_html=True,
                )
                st.caption(
                    "Bubble size scales with number of matching games · Dashed lines mark genre medians."
                )
                matrix_fig = build_genre_bubble_matrix_figure(genre_df)
                if matrix_fig is None:
                    st.info("Not enough genre data to render the bubble matrix under current filters.")
                else:
                    st.plotly_chart(
                        matrix_fig,
                        key="landscape_genre_matrix",
                        width="stretch",
                        theme=None,
                        config={
                            "displaylogo": False,
                            "modeBarButtonsToRemove": ["lasso2d", "select2d", "autoScale2d"],
                        },
                    )

    # 2. Indie vs. AA vs. AAA Studio Comparison (Cards + Matching Bar Chart in one panel)
    with st.container(border=True):
        st.markdown(
            '<div class="landscape-section-title">Indie vs. AA vs. AAA Studio Comparison</div>'
            '<p class="landscape-section-sub">'
            "Summary breakdown and side-by-side chart comparing pricing, player reception, "
            "critic scores, playtime engagement, and value across selected studio tiers."
            "</p>",
            unsafe_allow_html=True,
        )

        if studio_df.empty:
            st.info("No studio tier data available for the current filters.")
        else:
            total_tier_games = int(studio_df["game_count"].sum()) or 1
            cards_html: list[str] = []
            for _, row in studio_df.iterrows():
                tier = str(row["studio_tier"])
                accent_color = STUDIO_TIER_COLORS.get(tier, "#16624f")
                cnt = int(row["game_count"])
                share_pct = (cnt / total_tier_games) * 100.0
                avg_price_str = _fmt_opt(row.get("avg_price"), "${:.2f}")
                avg_score_str = _fmt_opt(row.get("avg_review_score_pct"), "{:.1f}%")
                avg_meta_str = _fmt_opt(row.get("avg_metacritic_score"), "{:.0f} / 100")
                avg_play_str = _fmt_opt(row.get("avg_playtime_hours"), "{:.1f} hrs")
                avg_hpd_str = _fmt_opt(row.get("avg_hours_per_dollar"), "{:.2f} hrs/$")

                cards_html.append(
                    f'<div class="studio-card" style="border-top-color: {accent_color};">'
                    f'<div class="studio-card__header">'
                    f'<span class="studio-card__tier">'
                    f'<span class="studio-card__dot" style="background-color: {accent_color};"></span>'
                    f"{html.escape(tier)}"
                    f"</span>"
                    f'<span class="studio-card__share">{cnt:,} games ({share_pct:.1f}%)</span>'
                    f"</div>"
                    f'<div class="studio-stat-row"><span class="studio-stat-row__label">Avg User Score</span><span class="studio-stat-row__val">{avg_score_str}</span></div>'
                    f'<div class="studio-stat-row"><span class="studio-stat-row__label">Avg Metacritic</span><span class="studio-stat-row__val">{avg_meta_str}</span></div>'
                    f'<div class="studio-stat-row"><span class="studio-stat-row__label">Avg Price</span><span class="studio-stat-row__val">{avg_price_str}</span></div>'
                    f'<div class="studio-stat-row"><span class="studio-stat-row__label">Avg Playtime</span><span class="studio-stat-row__val">{avg_play_str}</span></div>'
                    f'<div class="studio-stat-row"><span class="studio-stat-row__label">Avg Value</span><span class="studio-stat-row__val">{avg_hpd_str}</span></div>'
                    f"</div>"
                )

            st.markdown(
                f'<section class="studio-grid" aria-label="Studio Tier Summary">{"".join(cards_html)}</section>',
                unsafe_allow_html=True,
            )

            ctrl_col, _ = st.columns([1.1, 2.2])
            with ctrl_col:
                studio_metric_keys = list(STUDIO_COMPARISON_METRICS.keys())
                selected_studio_metric = st.selectbox(
                    "Compare Studio Tiers By",
                    options=studio_metric_keys,
                    index=0,
                    format_func=lambda k: STUDIO_COMPARISON_METRICS[k]["label"],
                    key="landscape_studio_metric",
                )

            studio_fig = build_studio_comparison_figure(studio_df, metric_col=selected_studio_metric)
            if studio_fig is None:
                st.info(
                    f"No valid values available for **{STUDIO_COMPARISON_METRICS[selected_studio_metric]['label']}** "
                    "under your current filters."
                )
            else:
                st.plotly_chart(
                    studio_fig,
                    key="landscape_studio_bar",
                    width="stretch",
                    theme=None,
                    config={"displayModeBar": False},
                )

    # 3. Live SQL Transparency Drawer for Tab 3
    with st.expander("🔍 View Genre & Studio SQL Queries (JOIN + GROUP BY)", expanded=False):
        st.caption("Genre Landscape query (`INNER JOIN game_genres` + `GROUP BY gg.genre`):")
        st.code(genre_sql, language="sql")
        st.caption("Studio Tier Comparison query (`GROUP BY g.studio_tier`):")
        st.code(studio_sql, language="sql")


def main() -> None:
    inject_design_system_css()
    init_scatter_state()
    meta = load_metadata()
    filters, sort_by = render_sidebar(meta)
    filter_key = _filters_to_cache_key(filters)

    kpi, _ = cached_kpi_summary(filter_key)
    games_df, executed_sql = cached_games_explorer(filter_key, sort_by=sort_by)
    genre_df, genre_sql = cached_genre_landscape(filter_key)
    studio_df, studio_sql = cached_studio_tier_comparison(filter_key)

    render_header_and_kpis(kpi, meta, executed_sql)

    tab_explorer, tab_scatter, tab_landscape = st.tabs(
        [
            "🎮 Game Explorer",
            "📈 Value vs. Reception Scatter",
            "🗺️ Genre & Studio Landscape",
        ]
    )

    with tab_explorer:
        explorer_modal_game = render_game_explorer_tab(games_df)

    with tab_scatter:
        scatter_modal_game = render_scatter_tab(games_df, sort_by)

    with tab_landscape:
        render_landscape_tab(genre_df, genre_sql, studio_df, studio_sql)

    # Single modal gate guarantees at most one @st.dialog opens per rerun across all tabs
    modal_game = scatter_modal_game or explorer_modal_game
    if modal_game is not None:
        open_game_detail_modal(modal_game)


if __name__ == "__main__":
    main()
