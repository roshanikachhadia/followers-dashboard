# 📈 FollowerScope — Social Media Analytics Dashboard

An interactive, executive-grade social media follower and audience intelligence dashboard built with **Streamlit**, **Plotly**, and **SQLite**.

🔗 **Live Demo:** [followers-dashboard-ewuf4g9mjso44b47wwvlct.streamlit.app](https://followers-dashboard-ewuf4g9mjso44b47wwvlct.streamlit.app) *(hosted on Streamlit Community Cloud — local SQLite storage resets on sleep/redeploy, so click **Load Expanded Demo Dataset** if the welcome screen appears).*

> [!NOTE]
> **Sample / Synthetic Data Notice:** This repository ships with **synthetic demo data** (`data/sample_data.csv` and `generate_data.py`). It is **not connected to live social media APIs**. Whenever built-in sample/synthetic accounts are loaded in the database, the dashboard explicitly labels them with a **🧪 SAMPLE / SYNTHETIC DATA** banner and badge. To analyze your own accounts, import a CSV or enter snapshots manually in **➕ Add Data**.

---

## 🌟 Key Features & Analytics

### 1. 📊 Overview (Executive Scorecard, Top Performer & Rule-Based Insights)
- **Total Audience Footprint**: Aggregated follower count from local SQLite snapshots across creators and platforms with period deltas.
- **Daily Growth Velocity**: Net followers gained per day across the selected window.
- **Explicit Top Performer Card**: Switch the exact criterion (`Absolute Follower Gain`, `Relative Growth %`, or `Total Followers`) with its plain-English definition, formula, snapshot dates, and tie detection.
- **7-Day & 30-Day Growth**: Closest-date lookback comparison that handles missing exact dates automatically. 30-day growth only appears when at least one account has a snapshot **20–45 days** before its latest date.
- **Rule-Based Insights**: Deterministic sentences generated directly from computed metrics (e.g., fastest 30-day platform, 7-day momentum, biggest ≠ fastest contrast, declining account alerts, and peak surge multiple) with each card citing the formula behind it. No LLM is used.
- **Dominant Platform & Velocity Leader**: Automatic detection of top audience share and fastest expanding channels.
- **Engagement Ratios**: Follower-to-Following leverage ratio and Followers per Post authority metric.
- **Audience Share Donut & Cumulative Area Expansion**: Visual breakdown of platform dominance and total ecosystem growth with exact hover details.

### 2. 📈 Growth (Velocity, Milestones & 7d / 30d Lookbacks)
- **Day-over-Day (DoD) Net Changes**: Color-coded daily gain/loss bars showing viral spikes and audience drops.
- **7-Day Rolling Trend**: Moving average trendline to eliminate noise and identify momentum shifts.
- **Milestone Projection Engine**: Automatically forecasts days until the next milestone (e.g., 10K, 25K, 50K, 100K) and estimated achievement date based on run rate.
- **Spike Detection**: Identifies top viral surge dates and single-day follower gains.

### 3. ⚔️ Compare Creators (Benchmarking, Heatmap & Leaderboards)
- **Head-to-Head Comparison**: Accurately compares active followers across creators using latest snapshots.
- **Growth Velocity Race**: Compares net follower gains across creators over custom periods.
- **Creator × Platform Heatmap**: Interactive matrix toggling between `Growth %`, `Current Followers`, and `Net Gain (Absolute)` with Strongest/Weakest combo and coverage-gap callouts.
- **Leaderboards**: Separate rankings for **Highest Followers**, **Largest Absolute Gain**, and **Highest Growth %** with built-in divergence checks.
- **Platform Footprint Comparison**: Multi-platform presence breakdown (Instagram, YouTube, Twitter, TikTok, LinkedIn, Threads, etc.).
- **Benchmarking Scorecard**: Tabular performance comparison with follower counts, net gains, and growth rates.

### 4. ➕ Add Data (CSV Import, Synthetic Generator & Manual Entry)
- **1-Click Demo Data**: Instantly seed pre-built synthetic multi-creator data from `data/sample_data.csv` (clearly labeled as sample/synthetic data).
- **Synthetic Data Generator**: Customize creator counts, platforms, date span, viral surge chance, and random seed via `generate_data.py` or the **Add Data** tab.
- **CSV Bulk Import**: Upload custom CSVs with column validation (`creator, platform, username, date, followers, following, posts`).
- **Manual Data Entry**: Clean accordions to add Creators, connect Social Accounts, and log Snapshots.

### 5. 🗂️ Raw Data & Single-Account Deep-Dive
- **Searchable Filtered Table**: Browse only the rows matching your active sidebar filters with keyword search.
- **Filtered CSV Export**: Download either the filtered snapshot rows or the computed account summary CSV (also available from the sidebar on every tab).
- **Single Account Deep-Dive**: Inspect any account's all-time peak, F/F ratio, followers/post, trajectory chart, 7d/30d growth, and snapshot log.

### 6. ℹ️ About
- Built-in tab guide (**Where to Click**), exact metric formulas, live data-source status, and database summary.

---

## ⚠️ Data Sources & Honest Labeling

- **Sample / Synthetic Data**: `data/sample_data.csv` and `generate_data.py` contain fabricated creator profiles (`Alice`, `Bob`, `Charlie`, `Diana`, `Evan`, `Fiona`, `George`, `Hannah`) generated for portfolio demonstration and testing.
- **Custom Local Data**: Any CSV imports or manual entries are stored locally in `followers_data.db` (SQLite). No external social media APIs are called.
- **Automatic UI Badges**: The sidebar, header, and top banner automatically display:
  - `🧪 SAMPLE / SYNTHETIC DATA` when only built-in synthetic demo accounts are loaded.
  - `🧪 MIXED SAMPLE + LOCAL DATA` when sample accounts are mixed with custom entries.
  - `💾 LOCAL SQLITE DATA` when only your own imported/manual records are loaded.

---

## 🚀 How to Run

### 1. Install Dependencies
```bash
pip install -r requirements.txt
```

### 2. (Optional) Seed Sample Data
```bash
python seed_db.py
```
*(Or simply click **"Load Pre-built Sample Dataset"** inside the dashboard web UI!)*

### 3. Launch Dashboard
```bash
streamlit run app.py
```

The app will open in your browser at `http://localhost:8501`.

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

