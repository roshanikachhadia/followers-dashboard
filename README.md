# 📈 FollowerScope — Social Media Analytics Dashboard

**FollowerScope** helps creators and social media teams track follower growth across multiple platforms in one place—making it easy to see which channels are accelerating, compare creators fairly, and catch momentum shifts without wrestling with spreadsheets.

🔗 **Live Demo:** [followers-dashboard-ewuf4g9mjso44b47wwvlct.streamlit.app](https://followers-dashboard-ewuf4g9mjso44b47wwvlct.streamlit.app) *(hosted on Streamlit Community Cloud — local SQLite storage resets on sleep/redeploy, so click **Load Expanded Demo Dataset** if the welcome screen appears).*

> [!NOTE]
> **Sample / Synthetic Data Notice:** This repository ships with **synthetic demo data** (`data/sample_data.csv` and `generate_data.py`). It is **not connected to live social media APIs**. Whenever built-in sample/synthetic accounts are loaded in the database, the dashboard explicitly labels them with a **🧪 SAMPLE / SYNTHETIC DATA** banner and badge. To analyze your own accounts, import a CSV or enter snapshots manually in **➕ Add Data**.

---

## 🎯 The Problem & Who It's For

**The problem:** Follower counts live scattered across Instagram, YouTube, TikTok, X/Twitter, LinkedIn, and Threads—and raw counts alone are misleading. A large account can add more total followers while growing much slower by percentage, and missing snapshot dates often break simple spreadsheet formulas.

**Who it's for:**
- **Content creators** tracking which platforms actually drive their audience momentum.
- **Social media managers & small teams** comparing multiple creators side by side without manual spreadsheet updates.
- **Analysts & learners** looking for a transparent, local-first dashboard where every metric, ranking, and insight traces back to an explicit formula.

---

## 📸 Screenshots

> *Add your captured PNG files to `docs/screenshots/` using the filenames below, then uncomment the image lines to display them on GitHub. (See the live app directly in the meantime at the [Live Demo](https://followers-dashboard-ewuf4g9mjso44b47wwvlct.streamlit.app) link above.)*

1. **Overview & Key Metrics** — Header badge, KPI cards, explicit **Top Performer** card, **7d/30d Lookbacks**, **Rule-Based Insights**, and **Overview** charts.
   <!-- ![FollowerScope Overview Dashboard](docs/screenshots/01-overview.png) -->
2. **Growth & Rolling Lookbacks** — Day-over-day change bars, 7-day rolling trend, milestone forecast, surge days, and per-account 7d/30d tables.
   <!-- ![FollowerScope Growth and Velocity](docs/screenshots/02-growth.png) -->
3. **Compare Creators & Heatmap** — Creator × Platform heatmap (toggled to `Growth %`), Growth Index, and the 3 separate leaderboards.
   <!-- ![FollowerScope Compare Creators and Heatmap](docs/screenshots/03-compare-creators.png) -->
4. **Add Data / Mobile View** — Validated CSV import & manual forms (or a phone-width screenshot showing responsive tabs and cards).
   <!-- ![FollowerScope Add Data and Mobile View](docs/screenshots/04-mobile-or-add-data.png) -->

---

## 🌟 Key Features

### Interactive Controls
- **Live Sidebar Filters**: Date presets (`All Time`, `Last 7/14/30 Days`, `Custom Range`) plus multi-select **Creators** and **Platforms** with 1-click *Select All* toggles.
- **Explicit Top Performer Switch**: Choose how "Top Performer" is defined (`Absolute Follower Gain`, `Relative Growth %`, or `Total Followers`) — the card shows the exact formula, snapshot range, and any ties.
- **Interactive Comparison Heatmap**: Toggle cells between `Growth %`, `Current Followers`, and `Net Gain (Absolute)` with Strongest/Weakest combos and coverage gaps highlighted.
- **Rich Hover Tooltips & Filtered Exports**: Every chart displays exact followers, dates, and period changes on hover; download the exact filtered rows (or computed account summary) as CSV from the sidebar or **Raw Data**.
- **Validated Data Input & Demo Seeding**: Upload CSVs (with upfront checks for blanks, bad/future dates, duplicates, commas, and oversized counts), enter creators/accounts/snapshots manually, or seed synthetic data in one click.

### Core Analytics
- **Latest-Snapshot Accuracy**: Totals and benchmarks compare each account's earliest vs. latest snapshot inside the active window (never summing across dates).
- **7-Day & 30-Day Rolling Lookbacks**: Uses the closest available prior snapshot when exact dates are missing; **30-day growth** appears only when qualifying history (20–45 days) exists.
- **Three Separate Leaderboards**: Ranks accounts by **Highest Followers**, **Largest Absolute Gain**, and **Highest Growth %** to show why *biggest ≠ fastest*.
- **Momentum, Milestones & Surges**: Day-over-day change bars, 7-day rolling average, next-milestone projection, and top viral surge days.
- **Growth Index & Engagement Ratios**: Normalizes each creator's window start to `100` for fair comparison, alongside Follower/Following ratio and Followers per Post.
- **Rule-Based Insights**: Deterministic summary sentences calculated straight from the active metrics (no LLM used), each citing its backing formula.

### App Map (6 Tabs)
| Tab | What You Can Do |
|---|---|
| **📊 Overview** | Track audience trajectory, platform share donut, cumulative expansion, and platform scorecard |
| **📈 Growth** | Inspect day-over-day changes, 7-day rolling trend, milestone forecast, surge days, and 7d/30d tables |
| **⚔️ Compare Creators** | Compare creators head-to-head with bar charts, the Creator × Platform heatmap, Growth Index, and 3 leaderboards |
| **➕ Add Data** | Import validated CSVs, seed/generate demo data, add creators/accounts/snapshots, or reset the DB |
| **🗂️ Raw Data** | Search filtered rows, export CSVs, and drill into any single account's metrics and snapshot log |
| **ℹ️ About** | Review the value proposition, tab guide, metric formulas, data-source status, and database totals |

*(Built-in empty states explain what to do next whenever a creator has no snapshots, a window has only one date, or filters match zero rows. Mobile-ready CSS wraps tabs, cards, and inputs cleanly on narrow screens.)*

---

## 🛠️ Tech Stack

| Technology | Why It Was Used |
|---|---|
| **Python** | Clean, readable language with strong data tooling and built-in `sqlite3`, `html`, `datetime`, and `logging` modules—keeping the whole app in one maintainable stack. |
| **Streamlit** | Turns Python scripts into an interactive web app (sidebar filters, tabs, forms, file upload/download, loading spinners) with zero frontend boilerplate and simple free hosting on Streamlit Community Cloud. |
| **Pandas** | Handles time-series date parsing, filtering, per-account grouping, rolling 7-day averages, closest-date lookbacks, and CSV import/export cleanly in a few lines. |
| **Plotly** | Builds interactive, responsive dark-themed charts (lines, stacked areas, donut, grouped bars, and Creator × Platform heatmap) with rich custom hover tooltips and zooming out of the box. |
| **SQLite** | Zero-setup, single-file relational database (`followers_data.db`) that enforces linked `creators → accounts → follower_snapshots` tables and `ON CONFLICT` upserts with no separate database server to manage. |

*(Also uses **NumPy** for safe numeric validation such as `NaN` / `inf` guards during CSV imports and chart scaling.)*

---

## ⚠️ Limitations & Honest Scope

- **No official social media APIs connected:** FollowerScope does **not** fetch live data from Instagram, YouTube, TikTok, X/Twitter, LinkedIn, or Threads. All data comes from **sample/synthetic files** (`data/sample_data.csv` / `generate_data.py`), **CSV imports**, or **manual snapshot entry**.
- **Sample / synthetic data labeling:** The built-in profiles (`Alice`, `Bob`, `Charlie`, `Diana`, `Evan`, `Fiona`, `George`, `Hannah`) are fabricated for demonstration. The sidebar, header, and top banner automatically display:
  - `🧪 SAMPLE / SYNTHETIC DATA` when only built-in synthetic demo accounts are loaded.
  - `🧪 MIXED SAMPLE + LOCAL DATA` when sample accounts are mixed with custom entries.
  - `💾 LOCAL SQLITE DATA` when only your own imported/manual records are loaded.
- **Ephemeral hosting storage:** On Streamlit Community Cloud, local SQLite (`followers_data.db`) resets whenever the app sleeps or redeploys. Locally, your data persists on disk.
- **No post-level engagement metrics:** Tracks `followers`, `following`, and `posts` counts per snapshot date — not likes, comments, views, impressions, or reach.
- **Single-user, no authentication:** Intended as a local-first analytics dashboard and portfolio project without user accounts or team permissions.
- **Simple linear forecasts & rule-based insights:** Milestone estimates assume the selected window's constant daily pace (no seasonality), and insights are deterministic sentences computed from active metrics (no LLM used).

---

## 🚀 How to Run (Local Setup)

**Prerequisites:** [Python 3.10+](https://www.python.org/downloads/) (Python 3.12 recommended) and [Git](https://git-scm.com/downloads).

### 1. Clone the repository
```bash
git clone https://github.com/roshanikachhadia/followers-dashboard.git
cd followers-dashboard
```

### 2. Create a virtual environment
- **Windows (PowerShell):**
  ```powershell
  py -3.12 -m venv .venv
  ```
- **macOS / Linux:**
  ```bash
  python3 -m venv .venv
  ```

### 3. Activate the virtual environment
- **Windows (PowerShell):**
  ```powershell
  .\.venv\Scripts\Activate.ps1
  ```
- **Windows (Command Prompt):**
  ```cmd
  .venv\Scripts\activate.bat
  ```
- **macOS / Linux:**
  ```bash
  source .venv/bin/activate
  ```

### 4. Install dependencies
```bash
pip install -r requirements.txt
```

### 5. (Optional) Seed sample data
```bash
python seed_db.py
```
*(You can skip this step and click **✨ Load Expanded Demo Dataset** on the welcome screen inside the app.)*

### 6. Run the app
```bash
streamlit run app.py
```

The dashboard will open in your browser at `http://localhost:8501`.

> **Troubleshooting tips:**
> - On Windows PowerShell, if `Activate.ps1` is blocked by execution policy, run: `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`
> - If `pip` or `streamlit` fails after moving the project folder, run them as modules instead: `.\.venv\Scripts\python.exe -m pip install -r requirements.txt` and `.\.venv\Scripts\python.exe -m streamlit run app.py` (or delete and recreate `.venv`).

---

## 🏗️ Architecture

```mermaid
flowchart LR
    U["User (Browser)"] --> UI["Streamlit UI (app.py)<br/>Filters, Tabs, Forms & Plotly Charts"]
    UI --> AN["Analytics Layer (app.py)<br/>Pandas, Lookbacks & Rule-Based Insights"]
    AN --> DL["Data Layer (database.py)<br/>Validation, Deduplication & CRUD"]
    DL --> DB[("SQLite<br/>(followers_data.db)")]
    DL --> CSV["CSV Files<br/>(sample_data.csv / Import & Export)"]
    GEN["generate_data.py<br/>(Synthetic Demo Data)"] -.-> CSV
    GEN -.-> DL
```

---

## 🗄️ Data Model

FollowerScope stores data locally in a single SQLite file (`followers_data.db`) using three linked tables:

**`creators` (1) → `accounts` (many) → `follower_snapshots` (many)**

```mermaid
erDiagram
    creators ||--o{ accounts : owns
    accounts ||--o{ follower_snapshots : records

    creators {
        INTEGER id PK
        TEXT name UK "NOT NULL"
    }

    accounts {
        INTEGER id PK
        INTEGER creator_id FK "references creators.id"
        TEXT platform "NOT NULL (unique w/ creator_id, username)"
        TEXT username "NOT NULL (leading @ stripped)"
    }

    follower_snapshots {
        INTEGER id PK
        INTEGER account_id FK "references accounts.id"
        TEXT date "NOT NULL (YYYY-MM-DD, unique w/ account_id)"
        INTEGER followers "NOT NULL (0 to 1,000,000,000,000)"
        INTEGER following "DEFAULT 0"
        INTEGER posts "DEFAULT 0"
    }
```

### Integrity Rules (enforced in `database.py`)
- **No duplicate creators or accounts:** creator names, platforms, and usernames are trimmed and matched case-insensitively (`LOWER(...)`), with leading `@` stripped from usernames.
- **One snapshot per account per date:** `UNIQUE(account_id, date)` plus `ON CONFLICT ... DO UPDATE` means re-importing or logging the same date updates that row instead of creating duplicates.
- **Safe counts:** `followers`, `following`, and `posts` must be finite whole numbers between `0` and `1,000,000,000,000`.
- **Clean deletes:** removing a creator explicitly deletes their snapshots and accounts (since SQLite keeps `ON DELETE CASCADE` off unless `PRAGMA foreign_keys = ON`).

---

## 📁 Project Structure

```
followerscope/
├── .streamlit/
│   └── config.toml          # Sleek modern dashboard theme configuration
├── data/
│   └── sample_data.csv      # Synthetic demo dataset (NOT live API data)
├── app.py                   # Main Streamlit analytics application
├── database.py              # SQLite database schema, migrations & CRUD operations
├── generate_data.py         # Configurable synthetic demo dataset generator
├── seed_db.py               # Seed script to populate database from sample CSV
├── reseed.py                # Reset & reseed script for fresh start
└── requirements.txt         # Project dependencies
```

---

## 🔮 Future Improvements

- **Official API connectors:** Add opt-in platform adapters (for example YouTube Data API v3, Instagram/Meta Graph API, LinkedIn, and X APIs) using secrets/environment variables for OAuth tokens while keeping CSV/manual entry as a fallback.
- **Authentication & multi-user workspaces:** Gate the dashboard behind login (for example OAuth/OIDC) and scope `creators` / `accounts` by `workspace_id` so multiple teams can safely share one hosted instance.
- **Scheduled automated snapshots:** Run a daily background job (such as a GitHub Actions cron workflow or worker service) with retry/backoff handling to collect snapshots automatically instead of manual logging.
- **Production database:** Replace local SQLite with a managed PostgreSQL database (for example Supabase or Neon) plus proper migrations (e.g., Alembic) so cloud deployments persist data across restarts and handle concurrent writes.
- **Richer analytics & testing:** Add post-level engagement metrics (likes, comments, views, reach, engagement rate), posting-frequency correlation, seasonality-aware forecasting, and move pure calculations (`compute_period_growth`, `generate_rule_based_insights`) into a unit-tested `analytics.py` module with `pytest`.

