# 📈 CreatorPulse — Social Media Analytics Dashboard

An interactive, executive-grade social media follower and audience intelligence dashboard built with **Streamlit**, **Plotly**, and **SQLite**.

---

## 🌟 Key Features & Analytics

### 1. 📊 Executive Scorecard & Overview
- **Total Audience Footprint**: Real-time aggregated follower count across creators and platforms with period deltas.
- **Daily Growth Velocity**: Net followers gained per day across the selected window.
- **Dominant Platform & Velocity Leader**: Automatic detection of top audience share and fastest expanding channels.
- **Engagement Ratios**: Follower-to-Following leverage ratio and Followers per Post authority metric.
- **Audience Share Donut & Cumulative Area Expansion**: Visual breakdown of platform dominance and total ecosystem growth.

### 2. 🚀 Velocity, Volatility & Milestone Forecasting
- **Day-over-Day (DoD) Net Changes**: Color-coded daily gain/loss bars showing viral spikes and audience drops.
- **7-Day Rolling Trend**: Moving average trendline to eliminate noise and identify momentum shifts.
- **Milestone Projection Engine**: Automatically forecasts days until the next milestone (e.g., 10K, 25K, 50K, 100K) and estimated achievement date based on run rate.
- **Spike Detection**: Identifies top viral surge dates and single-day follower gains.

### 3. ⚔️ Cross-Creator Benchmarking
- **Head-to-Head Comparison**: Accurately compares active followers across creators using latest snapshots.
- **Growth Velocity Race**: Compares net follower gains across creators over custom periods.
- **Platform Footprint Comparison**: Multi-platform presence breakdown (Instagram, YouTube, Twitter, TikTok, etc.).
- **Benchmarking Scorecard**: Tabular performance comparison with follower counts, net gains, and growth rates.

### 4. 🔍 Account Deep-Dive & Diagnostics
- Drill down into any individual creator account to inspect:
  - All-time high / historical peak
  - Follower-to-Following ratio & Posts count
  - Individual growth curve
  - Granular historical snapshot log with day-over-day changes

### 5. ⚙️ Data Studio & Management
- **1-Click Demo Data**: Instantly seed pre-built multi-creator historical data from `data/sample_data.csv`.
- **CSV Bulk Import**: Upload custom CSVs with column validation (`creator, platform, username, date, followers, following, posts`).
- **Export View**: 1-click download of the active filtered dataset as CSV.
- **Manual Data Entry**: Clean accordions to add Creators, connect Social Accounts, and log Snapshots.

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
followers-dashboard/
├── .streamlit/
│   └── config.toml          # Sleek modern dashboard theme configuration
├── data/
│   └── sample_data.csv      # Sample multi-creator dataset
├── app.py                   # Main Streamlit analytics application
├── database.py              # SQLite database schema, migrations & CRUD operations
├── seed_db.py               # Seed script to populate database from CSV
├── reseed.py                # Reset & reseed script for fresh start
└── requirements.txt         # Project dependencies
```

