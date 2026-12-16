# Steam Video Game Explorer — Interactive Portfolio Dashboard

[![Live Dashboard — Streamlit](https://static.streamlit.io/badges/streamlit_badge_black_white.svg)](https://steam-game-explorer-dashboard.streamlit.app/)

**Live App:** [steam-game-explorer-dashboard.streamlit.app](https://steam-game-explorer-dashboard.streamlit.app/)

An interactive data analytics dashboard built with **Python**, **SQL (`sqlite3`)**, **Plotly**, and **Streamlit** to help players and analysts explore **22,719 curated Steam video games** by studio tier (`Indie`, `AA`, `AAA`), gameplay genre, player mode, playtime engagement, pricing value, and player vs. critic reception.

> **Status:** Live on Streamlit Community Cloud — Phases 1–6 complete (Data Pipeline, SQL Query Engine, Interactive Game Explorer, Value vs. Reception Scatter Plot, Genre & Studio Landscape, & Cloud Deployment).

---

## Project Goals & Architecture

This project is designed as a public, link-ready portfolio piece (built to be shared via **Streamlit Community Cloud**) that demonstrates end-to-end data skills:
1. **Python Data Engineering & Cleaning (`pandas`):** Transforming 155,369 raw Steam store records into a clean, relational SQLite database with strict anti-shovelware, schema-normalization, and pricing data-quality rules — reproducible in one command (`python src/data_pipeline.py --refresh`).
2. **Parameterized SQL Analytics (`sqlite3`):** Every filter, KPI metric, and table view runs read-only (`?mode=ro`), parameterized SQL queries (`?` placeholders to prevent SQL injection) — with a live **"🔍 View Live SQL Query"** drawer in the UI so visitors and technical reviewers can inspect the exact SQL behind their filter clicks.
3. **Cohesive Portfolio UI:** Styled using the exact WCAG-verified color tokens (`#ffffff` background, `#f7f7f5` warm surfaces, `#e4e4e0` borders, `#16624f` deep teal accent, `#17181a` ink) and typography (`Space Grotesk` + `JetBrains Mono`) from my [Personal Website](https://github.com/MrMusselwhite/Personal-Website).

---

## What Has Been Built (Phases 1–6)

### Phase 1: Data Cleaning & Anti-Shovelware Pipeline (`src/data_pipeline.py`)
Source dataset: Public Steam Games Dataset (`FronkonGames/steam-games-dataset`, **155,369** raw rows via Hugging Face's auto-converted Parquet shards; snapshot refreshed **14 Dec 2026**, releases through **Dec 2026**).

Key cleaning and feature-engineering decisions:
- **Reproducible One-Command Refresh (`--refresh`):**
  - Automatically queries Hugging Face's `/parquet` metadata API, downloads all current Parquet shards (currently 2 shards: `0000.parquet` + `0001.parquet`), combines them into `data/raw_steam_games.parquet` (gitignored), normalizes column names/list fields, rebuilds `data/steam_games.db`, and stamps the refresh date into a `dataset_metadata` table displayed in the dashboard header.
- **Anti-Shovelware & Portfolio-Safe Quality Gate:**
  - Requires at least **10 minutes** of recorded average playtime, a valid Steam cover art URL (`header_image`), and at least one valid gameplay genre (no hard minimum review-count gate, so notable late-2025/2026 releases remain discoverable).
  - Excludes Playtests, Demos, Soundtracks/OSTs, Dedicated Servers, SDKs, Benchmarks, desktop software utilities (*Wallpaper Engine*, *Soundpad*, *Lossless Scaling*, *3DMark*, *Source Filmmaker*, etc.), and explicit NSFW shovelware.
  - Result: **22,719** community-vetted video games (**21,068** with SteamSpy positive/negative review splits + **1,651** labeled `Unrated` where SteamSpy omitted review splits, including titles like *Hollow Knight: Silksong*, *ARC Raiders*, and *PEAK*).
- **Design Decision — Single-Source Pipeline & SQL `NULL` Integrity (No External API Backfill):**
  - The upstream `FronkonGames/steam-games-dataset` derives `Positive`/`Negative` review splits from SteamSpy, which has sparse review-split coverage for many late-2025/2026 titles even when Steam `Recommendations` and playtime are populated.
  - **Intentional decision:** Rather than introducing a brittle secondary API dependency (e.g., scraping `store.steampowered.com/appreviews`) that could throttle or break future refreshes, the pipeline stays **100% single-source and hands-off reproducible** via `python src/data_pipeline.py --refresh`.
  - **Zero KPI distortion:** Missing `review_score_pct` and `wilson_score` values are stored as **SQL `NULL`** (never `0%`), and `total_reviews` falls back to Steam `Recommendations` when `positive + negative == 0`. Because SQLite `AVG()` automatically ignores `NULL`, aggregate KPIs (`Avg User Score`, `Avg Metacritic`, `Avg Price`, `Avg Value`) remain mathematically accurate (`77.88%` across all rows = `77.88%` across rated rows only), while defaulting the sidebar `Minimum User Score (%)` slider to `0%` ensures unrated new releases stay immediately searchable.
- **Dedicated Studio Tier Classification (`Indie`, `AA`, `AAA`):**
  - Separated `'Indie'` out of the gameplay genre list into its own dedicated studio classifier (`studio_tier` and `is_indie`), keeping gameplay genres clean (`Action`, `Adventure`, `RPG`, `Strategy`, `Simulation`, `Casual`, `Sports`, `Racing`, `Massively Multiplayer`, `Education`).
  - Breakdown: **17,478 Indie** · **3,824 AA (Mid-Tier)** · **1,417 AAA (Major Studio)**.
- **Fixing Delisted & Subscription `$0.00` Price Bugs:**
  - In raw Steam API scrapes, delisted/replaced paid editions (e.g., *Grand Theft Auto V Legacy*, *FIFA 21–23*, *Yakuza 0*, *Rocket League*) and temporary 100%-off promos or subscription-only entries default to `price = 0.0`.
  - The pipeline recovers real non-zero prices from `Initial price` or Steam's `packages` JSON where available, excludes subscription-only `"Free"` tags, and stores unpurchasable/delisted editions as SQL **`NULL`** (`is_free = 0`) so `AVG(price)` and `"Free-to-Play Only"` stay accurate.
- **Derived Analytical Metrics:**
  - `wilson_score`: Lower bound of the 95% Wilson score confidence interval (SteamDB-style ranking that balances review ratio with review volume; `NULL` when unrated).
  - `metacritic_score`: Converted `0` values to SQL `NULL` so critic averages aren't artificially dragged down.
  - `avg_playtime_hours`, `median_playtime_hours`, `playtime_tier`, `hours_per_dollar`, and `estimated_owners_mid`.

### Phase 2: Relational SQLite Schema & Query Engine (`src/sql_queries.py`)
Normalized 4-table SQLite database (`data/steam_games.db`, ~26.4 MB, indexed for sub-second filtering):
- **`games`** (`22,719` rows) — primary game metrics, studio tier, pricing, ratings, playtime, and cover art URL.
- **`game_genres`** (`46,186` rows) — normalized `(app_id, genre)` bridge table queried via `EXISTS` / `INNER JOIN`.
- **`game_modes`** (`82,627` rows) — normalized `(app_id, mode)` bridge table (`Single-player`, `Online Co-op`, `PvP`, `Full controller support`, `Steam Workshop`, etc.).
- **`dataset_metadata`** (`4` rows) — records `refreshed_at`, `source_dataset`, `raw_row_count`, and `clean_game_count` for the dashboard's top freshness badge.

Implemented read-only parameterized SQL functions:
- `get_filter_metadata()` — populates dynamic filter controls and counts.
- `query_kpi_summary()` — computes live filtered KPI metrics (`Matching Games`, `Indie Share %`, `Avg User Score`, `Avg Metacritic`, `Avg Playtime`, `Avg Price`).
- `query_games_explorer()` — powers the full scrollable explorer table and live SQL preview.
- `query_genre_landscape()` & `query_studio_tier_comparison()` — SQL `JOIN` + `GROUP BY` aggregations powering Tab 3 (Genre & Studio Landscape).

### Phase 3: Dashboard Shell & Tab 1 — Game Explorer (`app.py`, `.streamlit/config.toml`)
- **Focused 6-Filter Sidebar + Reset Button:** Search by Title/Developer, Studio Tier (`Indie` / `AA` / `AAA`), Gameplay Genre, Player Mode & Features, Max Price / Free-to-Play, Average Playtime, Minimum User Score, and Sort Order.
- **Top KPI Bar + Live SQL Drawer:** Updates dynamically on every filter change.
- **Tab 1 ("🎮 Game Explorer"):**
  - Virtualized `st.dataframe` displaying **all matching games** with clickable column-header sorting, mini Steam cover art thumbnails (`ImageColumn`), User Score progress bars, Metacritic, Playtime, Price (`$XX.XX`, `$0.00` for Free, `—` for Delisted), and direct Steam Store links.
  - **Clean Row-Click Modal (`@st.dialog`):** Nothing pops up on initial page load; clicking any row opens a centered **Game Details** modal with full cover art, developer/publisher, description, 6-metric stats grid (including `Value: hrs/$`), and `"Open on Steam Store ↗"` link — plus a contextual **`🔍 View more details`** button above the table.

### Phase 4: Tab 2 — Value vs. Reception Scatter Plot (`src/charts.py`, `app.py`)
- **4 One-Click User Score Preset Story Buttons:**
  1. **⏱️ Playtime vs. User Score** (log-scaled playtime + median quadrant guides for *Quick Gems* vs. *Endless Favorites*)
  2. **💵 Price vs. User Score** (linear USD price + median quadrant guides for *Budget Gems* vs. *Acclaimed Premium*)
  3. **⭐ Reviews vs. User Score** (log-scaled review volume + median quadrant guides for *Hidden Gems* vs. *Mainstream Classics*)
  4. **🎯 Critic vs. User Score** (Metacritic vs. Steam players with a `y = x` parity diagonal and dynamic *Players > Critics* split)
- **Collapsible `⚙️ Customize Axes & Display` Panel:** Lets visitors swap X/Y metrics across 10 numeric dimensions, color by `Studio Tier`, `Primary Genre`, `Steam Rating Tier`, `Playtime Tier`, or continuous `User Score (%)`, scale bubbles by `Total Reviews`, `Peak Players`, `Avg Playtime`, `User Score (%)`, or `Uniform Size`, toggle log scales/reference guides, and adjust WebGL point density (**Top 1,500** default up to **All matching games**).
- **Unified Click-to-Modal Details:** Clicking any scatter point opens the same **Game Details** modal as Tab 1, backed by independent per-tab selection state and a single modal gate so Tabs 1 and 2 never collide.

### Phase 5: Tab 3 — Genre & Studio Landscape (`src/charts.py`, `app.py`)
- **Horizontal Genre Ranking Bar Chart:** Filter-reactive genre leaderboard powered by `query_genre_landscape()` (`INNER JOIN game_genres` + `GROUP BY`), switchable across 6 metrics (`Avg Playtime`, `Avg User Score %`, `Avg Price`, `Value hrs/$`, `Number of Games`, and `Indie Share %`).
- **Genre Bubble Matrix:** Plots `Avg Playtime` vs. `Avg User Score` with bubble size scaled by game count, direct genre labels, and median reference guides.
- **Indie vs. AA vs. AAA Studio Comparison:** Side-by-side studio tier summary cards and a metric-selectable bar chart powered by `query_studio_tier_comparison()`, plus a collapsible **View Genre & Studio SQL Queries** drawer and `@st.cache_data` query caching for fast cloud performance.

### Phase 6: Cloud Deployment (Streamlit Community Cloud)
- **Live URL:** [steam-game-explorer-dashboard.streamlit.app](https://steam-game-explorer-dashboard.streamlit.app/), auto-deploying from `main`.
- **Cloud Reliability Hardening:** Uses cross-platform `.as_uri()` read-only SQLite URI connections wrapped in `contextlib.closing(...)` and RAM-bounded `@st.cache_data` (`max_entries` + `ttl=3600`) for stable performance on Streamlit Community Cloud.
- **End-to-End Verification:** Verified via automated Streamlit `AppTest` and live browser QA across sidebar filters/reset, Game Explorer row-click modal, scatter presets, Genre & Studio charts, and SQL drawers.
- **Automated Updates:** Running `python src/data_pipeline.py --refresh` and pushing the updated `data/steam_games.db` to `main` automatically redeploys the live dashboard.

---

## Completed Roadmap (Phases 4–6)

- [x] **Phase 4 — Tab 2 (`📈 Value vs. Reception Scatter`):**
  - Interactive WebGL Plotly scatter plot with **4 one-click User Score Preset Story Buttons**, collapsible **Customize Axes & Display** controls, analytical quadrant/parity overlays, and click-to-modal Game Details.
- [x] **Phase 5 — Tab 3 (`🗺️ Genre & Studio Landscape`):**
  - **Horizontal Genre Ranking Bar Chart** across 6 metrics, **Genre Bubble Matrix** (`Avg Playtime` vs. `Avg User Score`), **Indie vs. AA vs. AAA Studio Comparison** cards + bar chart, and live `JOIN` + `GROUP BY` SQL drawer.
- [x] **Phase 6 — Final Deployment & Portfolio Linking:**
  - Published live on Streamlit Community Cloud at [steam-game-explorer-dashboard.streamlit.app](https://steam-game-explorer-dashboard.streamlit.app/) with automatic deploys from `main`, ready to link from LinkedIn and my Personal Website.

---

## Repository Structure

```text
video_game_dashboard/
├── .devcontainer/
│   └── devcontainer.json    # Cloud devcontainer environment configuration
├── .streamlit/
│   └── config.toml          # Light theme tokens matching Personal-Website (#16624f teal)
├── data/
│   └── steam_games.db       # Cleaned, indexed SQLite database (22,719 games)
├── src/
│   ├── charts.py            # Phase 4+: Reusable Plotly charting engine, presets & design tokens
│   ├── data_pipeline.py     # Phase 1: Python ETL, anti-shovelware gate, studio tiers & price cleaning
│   └── sql_queries.py       # Phase 2: Read-only parameterized SQL query engine & SQL formatter
├── app.py                   # Phase 3+: Streamlit web application
├── requirements.txt         # Python dependencies
└── README.md
```

---

## Running Locally

1. **Create and activate a virtual environment** (first time only):
   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   pip install -r requirements.txt
   ```

2. **Start the dashboard locally:**
   ```bash
   source .venv/bin/activate
   streamlit run app.py
   ```
   Open **http://localhost:8501** in your browser. Press **`Ctrl + C`** in the terminal to stop the server.

3. *(Optional)* **Refresh the dataset from Hugging Face & rebuild the SQLite database** (one command — automatically downloads all current Parquet shards, combines them, cleans the catalog, and updates `data/steam_games.db` + the header refresh date):
   ```bash
   python src/data_pipeline.py --refresh
   ```
   Or rebuild from an already-downloaded local `data/raw_steam_games.parquet`:
   ```bash
   python src/data_pipeline.py
   ```
