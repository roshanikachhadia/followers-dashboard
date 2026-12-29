import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime, timedelta
import os
import html
import traceback

from database import (
    create_tables,
    add_creator,
    get_all_creators,
    delete_creator,
    add_account,
    get_all_accounts,
    delete_account,
    add_snapshot,
    delete_snapshot,
    load_data_from_db,
    import_csv_data,
    seed_sample_data,
    generate_and_seed_data,
    clear_all_data,
    UserFacingError
)


def friendly_error(exc, action="That action"):
    """Describe an expected failure in plain words for the UI.

    The full traceback is printed to the terminal running FollowerScope so the
    details stay available for debugging without overwhelming the user.
    """
    if isinstance(exc, UserFacingError):
        # Already plain language; database.py logged the technical details.
        return str(exc)
    traceback.print_exc()
    if isinstance(exc, FileNotFoundError):
        return f"{action} failed: a required file is missing. Check that the file exists, then try again."
    if isinstance(exc, PermissionError):
        return (
            f"{action} failed: you don't have permission to read or write that file. "
            "Check the file and folder permissions, then try again."
        )
    if isinstance(exc, UnicodeDecodeError):
        return f"{action} failed: that file is not UTF-8 text. Re-save it as a UTF-8 CSV and try again."
    if isinstance(exc, pd.errors.EmptyDataError):
        return f"{action} failed: the file is empty. Add a header row plus at least one data row, then try again."
    if isinstance(exc, pd.errors.ParserError):
        return (
            f"{action} failed: the CSV could not be parsed. Check for unclosed quotation marks or "
            "extra/missing commas, re-export it from Excel or Google Sheets as CSV, and try again."
        )
    if isinstance(exc, ValueError):
        return (
            f"{action} failed: a value is not in the expected format — use dates as YYYY-MM-DD "
            "(for example 2023-10-31) and counts as plain numbers (for example 48250)."
        )
    return (
        f"{action} failed ({type(exc).__name__}). The full details were written to the terminal "
        "running FollowerScope — check there, correct the input, and try again."
    )


# ---------------------------------------------------------
# 1. PAGE CONFIGURATION & THEME STYLING
# ---------------------------------------------------------
st.set_page_config(
    page_title="FollowerScope • Social Analytics Dashboard",
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="auto"
)

try:
    create_tables()
except Exception as e:
    st.error(friendly_error(e, "Preparing the local database"))
    st.info(
        "FollowerScope could not open `followers_data.db`. If the file is corrupted, restore it "
        "from a backup or move it out of this folder and reload the page to start fresh."
    )
    st.stop()

PLATFORM_COLORS = {
    "Instagram": "#E1306C",
    "Twitter": "#1DA1F2",
    "TikTok": "#00F2FE",
    "YouTube": "#FF0000",
    "LinkedIn": "#0A66C2",
    "Facebook": "#1877F2",
    "Threads": "#FFFFFF",
    "Pinterest": "#BD081C"
}
DEFAULT_PALETTE = px.colors.qualitative.Bold

# Custom CSS for modern glassmorphism & executive dashboard cards
st.markdown("""
<style>
    /* Metric Card Styling */
    div[data-testid="stMetric"] {
        background: linear-gradient(135deg, rgba(30, 41, 59, 0.7) 0%, rgba(15, 23, 42, 0.8) 100%);
        border: 1px solid rgba(255, 255, 255, 0.08);
        border-radius: 12px;
        padding: 16px 20px;
        box-shadow: 0 4px 20px rgba(0, 0, 0, 0.25);
        backdrop-filter: blur(8px);
        min-width: 0;
        overflow: hidden;
        transition: transform 0.2s ease, border-color 0.2s ease;
    }
    div[data-testid="stMetric"]:hover {
        transform: translateY(-2px);
        border-color: rgba(99, 102, 241, 0.5);
    }
    div[data-testid="stMetric"] label {
        font-weight: 600;
        text-transform: uppercase;
        font-size: 0.75rem !important;
        letter-spacing: 0.08em;
        color: #94A3B8 !important;
        white-space: normal !important;
    }
    div[data-testid="stMetric"] [data-testid="stMetricValue"] {
        font-size: clamp(1.15rem, 2.1vw, 1.85rem) !important;
        font-weight: 700 !important;
        color: #F8FAFC !important;
        white-space: normal !important;
        overflow-wrap: anywhere;
        line-height: 1.2 !important;
    }
    div[data-testid="stMetric"] [data-testid="stMetricDelta"] {
        white-space: normal !important;
        line-height: 1.25 !important;
    }

    /* Tab bar refinement (wraps cleanly on narrow windows so no tab is cut off) */
    .stTabs [data-baseweb="tab-list"] {
        display: flex;
        flex-wrap: wrap;
        gap: 6px 8px;
        background-color: rgba(15, 23, 42, 0.4);
        padding: 6px;
        border-radius: 12px;
        border: 1px solid rgba(255, 255, 255, 0.06);
    }
    .stTabs [data-baseweb="tab"] {
        border-radius: 8px;
        padding: 8px 14px;
        font-weight: 600;
        font-size: 0.9rem;
        color: #94A3B8;
        border: none !important;
        white-space: nowrap;
    }
    .stTabs [aria-selected="true"] {
        background-color: #6366F1 !important;
        color: #FFFFFF !important;
        box-shadow: 0 2px 10px rgba(99, 102, 241, 0.4);
    }

    /* Radio button wrapping on narrow viewports */
    div[data-testid="stRadio"] > div {
        flex-wrap: wrap;
        gap: 6px 14px;
    }

    /* Responsive Header & Badges */
    .hdr-title {
        margin: 0;
        font-size: clamp(1.55rem, 3.2vw, 2.2rem);
        font-weight: 800;
        color: #F8FAFC;
    }
    .hdr-badges {
        text-align: right;
        padding-top: 10px;
    }

    /* Badges & Highlights */
    .badge-pill {
        display: inline-block;
        padding: 4px 10px;
        border-radius: 9999px;
        font-size: 0.75rem;
        font-weight: 600;
        background: rgba(99, 102, 241, 0.15);
        color: #A5B4FC;
        border: 1px solid rgba(99, 102, 241, 0.3);
        max-width: 100%;
        white-space: normal;
    }
    .badge-surge {
        background: rgba(16, 185, 129, 0.15);
        color: #6EE7B7;
        border: 1px solid rgba(16, 185, 129, 0.3);
    }
    
    /* Chart container & overflow safety */
    .plot-container, .stPlotlyChart {
        border-radius: 12px;
        max-width: 100%;
        overflow-x: auto;
        -webkit-overflow-scrolling: touch;
    }

    /* Narrow / split-screen / tablet responsiveness */
    @media (max-width: 1024px) {
        div[data-testid="stHorizontalBlock"] {
            flex-wrap: wrap !important;
        }
        div[data-testid="stHorizontalBlock"] > div[data-testid="column"],
        div[data-testid="stHorizontalBlock"] > div[data-testid="stColumn"] {
            min-width: min(220px, 100%) !important;
            flex: 1 1 220px !important;
        }
        div[data-testid="stMetric"] {
            padding: 12px 14px;
        }
        .stTabs [data-baseweb="tab"] {
            padding: 6px 10px;
            font-size: 0.82rem;
        }
    }
    @media (max-width: 768px) {
        .hdr-badges {
            text-align: left;
            padding-top: 0;
            margin-bottom: 10px;
        }
        .block-container {
            padding-left: 1rem !important;
            padding-right: 1rem !important;
        }
    }
    /* Phone touch targets & iOS Safari zoom prevention */
    @media (max-width: 640px) {
        .stButton > button,
        .stDownloadButton > button,
        .stFormSubmitButton > button {
            width: 100%;
            min-height: 44px;
        }
        .stTabs [data-baseweb="tab"] {
            min-height: 40px;
            flex: 1 1 auto;
            justify-content: center;
        }
        div[data-baseweb="input"] input,
        div[data-baseweb="select"] input,
        textarea {
            font-size: 16px !important;
        }
        div[data-testid="stDataFrame"] {
            overflow-x: auto;
            -webkit-overflow-scrolling: touch;
        }
    }
</style>
""", unsafe_allow_html=True)


# ---------------------------------------------------------
# 2. HELPER FUNCTIONS (Canonical Formatting & Chart Theme)
# ---------------------------------------------------------
DATE_FMT_UI = "%b %d, %Y"   # e.g., Oct 31, 2023 (used everywhere in UI)
DATE_FMT_CSV = "%Y-%m-%d"   # ISO 8601 (used in CSV exports & filenames)

def fmt_count(num):
    """Exact comma-separated follower/post count (e.g., 48,250)."""
    if pd.isna(num):
        return "0"
    return f"{int(round(float(num))):,d}"

def fmt_delta(num):
    """Exact signed comma-separated change (e.g., +1,250 or -40)."""
    if pd.isna(num):
        return "+0"
    return f"{int(round(float(num))):+,d}"

def fmt_pct(num, signed=True):
    """Consistent 1-decimal percentage (e.g., +24.3% or 24.3%)."""
    if pd.isna(num):
        return "0.0%"
    return f"{float(num):+.1f}%" if signed else f"{float(num):.1f}%"

def fmt_date(val):
    """Consistent UI date string (e.g., Oct 31, 2023)."""
    if pd.isna(val):
        return "N/A"
    return pd.to_datetime(val).strftime(DATE_FMT_UI)

def safe_pct(numerator, denominator):
    """Return numerator / denominator * 100.0, or 0.0 when denominator is zero/NaN."""
    if pd.isna(denominator) or float(denominator) <= 0:
        return 0.0
    return float(numerator) / float(denominator) * 100.0

def format_change_str(current, previous, fallback="Window start"):
    """Format period-over-period change consistently (e.g., '+1,250 (+3.4%)')."""
    if pd.isna(previous):
        return fallback
    diff = float(current) - float(previous)
    if float(previous) > 0:
        return f"{fmt_delta(diff)} ({fmt_pct(diff / float(previous) * 100.0)})"
    return fmt_delta(diff)

def format_rank_badge(rank):
    """Map numeric rank (1-indexed) to a medal emoji or '#n' label."""
    return {1: "🥇", 2: "🥈", 3: "🥉"}.get(int(rank), f"#{int(rank)}")

def summarize_period_growth(acc_summary_df, suffix, target_days, wide_threshold):
    """Aggregate portfolio-level rolling lookback metrics for '7d' or '30d'."""
    g_col = f"growth_{suffix}"
    ref_col = f"ref_followers_{suffix}"
    gap_col = f"days_gap_{suffix}"
    exact_col = f"exact_{suffix}_match"
    matched = acc_summary_df.dropna(subset=[g_col])
    missing_count = len(acc_summary_df) - len(matched)
    if matched.empty:
        return {
            "has_data": False,
            "total_growth": 0,
            "total_ref": 0,
            "total_pct": 0.0,
            "exact_count": 0,
            "approx_count": 0,
            "far_count": 0,
            "min_gap": 0,
            "max_gap": 0,
            "missing_count": missing_count,
        }
    total_growth = int(matched[g_col].sum())
    total_ref = int(matched[ref_col].sum())
    return {
        "has_data": True,
        "total_growth": total_growth,
        "total_ref": total_ref,
        "total_pct": (total_growth / total_ref * 100.0) if total_ref > 0 else 0.0,
        "exact_count": int((matched[exact_col] == True).sum()),
        "approx_count": int((matched[exact_col] == False).sum()),
        "far_count": int(((matched[gap_col] - target_days).abs() > wide_threshold).sum()),
        "min_gap": int(matched[gap_col].min()),
        "max_gap": int(matched[gap_col].max()),
        "missing_count": missing_count,
    }

def render_lookback_strip(summary, period_label, target_days, wide_threshold, gap_title, missing_delta, range_note=""):
    """Render a reusable 3-column KPI strip for 7-day or 30-day rolling growth."""
    c1, c2, c3 = st.columns(3)
    with c1:
        if summary["has_data"]:
            sym = "▲" if summary["total_growth"] >= 0 else "▼"
            st.metric(
                label=f"{period_label} Follower Growth (~{target_days}d ago)",
                value=fmt_delta(summary["total_growth"]),
                delta=f"{sym} {fmt_pct(summary['total_pct'])} vs closest snapshot{range_note}",
            )
        else:
            st.metric(
                label=f"{period_label} Follower Growth (~{target_days}d ago)",
                value="N/A",
                delta="Need ≥2 dates per account",
            )
    with c2:
        if summary["has_data"]:
            gap_label = (
                f"{summary['min_gap']}d"
                if summary["min_gap"] == summary["max_gap"]
                else f"{summary['min_gap']}d–{summary['max_gap']}d"
            )
            gap_note = (
                f"⚠️ Some gaps > {wide_threshold}d from target"
                if summary["far_count"] > 0
                else f"Within ±{wide_threshold}d of exact {target_days}-day target"
            )
            st.metric(label=gap_title, value=gap_label, delta=gap_note)
        else:
            st.metric(label=gap_title, value="N/A", delta="No prior snapshot")
    with c3:
        st.metric(
            label=f"{period_label} Date Matching",
            value=f"{summary['exact_count']} exact · {summary['approx_count']} closest",
            delta=missing_delta if summary["missing_count"] > 0 else "All monitored accounts matched",
        )

def build_lookback_table(acc_summary_df, suffix, target_days, wide_threshold, include_missing=False):
    """Build a sorted per-account rolling lookback breakdown DataFrame ('7d' or '30d')."""
    g_col = f"growth_{suffix}"
    pct_col = f"growth_{suffix}_pct"
    ref_date_col = f"ref_date_{suffix}"
    ref_f_col = f"ref_followers_{suffix}"
    gap_col = f"days_gap_{suffix}"
    rows = []
    for _, row in acc_summary_df.iterrows():
        if pd.notna(row[g_col]):
            gap = int(row[gap_col])
            if gap == target_days:
                match_label = f"✅ Exact ({target_days}d)"
            elif abs(gap - target_days) <= wide_threshold:
                match_label = f"≈ Closest ({gap}d)"
            else:
                match_label = f"⚠️ Wide gap ({gap}d)"
            rows.append({
                "Creator": row["creator"],
                "Platform": row["platform"],
                "Latest Date": row["latest_date"],
                "Latest": fmt_count(row["latest_followers"]),
                f"Ref Date (~{target_days}d ago)": row[ref_date_col],
                "Ref Followers": fmt_count(row[ref_f_col]),
                "Match": match_label,
                f"{target_days}d Gain": fmt_delta(row[g_col]),
                f"{target_days}d %": fmt_pct(row[pct_col]),
                "_sort": float(row[g_col]),
            })
        elif include_missing:
            rows.append({
                "Creator": row["creator"],
                "Platform": row["platform"],
                "Latest Date": row["latest_date"],
                "Latest": fmt_count(row["latest_followers"]),
                f"Ref Date (~{target_days}d ago)": "—",
                "Ref Followers": "—",
                "Match": "N/A (<2 dates)",
                f"{target_days}d Gain": "N/A",
                f"{target_days}d %": "N/A",
                "_sort": float("-inf"),
            })
    return pd.DataFrame(rows).sort_values("_sort", ascending=False).drop(columns=["_sort"])

def format_number(num):
    """Compact suffix formatter for tight spaces (e.g., 48.2K, 1.2M, 3.4B, 1.0T)."""
    if pd.isna(num):
        return "0"
    num = float(num)
    if not np.isfinite(num):
        return "0"
    sign = "-" if num < 0 else ""
    num = abs(num)
    if num >= 1_000_000_000_000:
        return f"{sign}{num / 1_000_000_000_000:.1f}T"
    elif num >= 1_000_000_000:
        return f"{sign}{num / 1_000_000_000:.1f}B"
    elif num >= 1_000_000:
        return f"{sign}{num / 1_000_000:.1f}M"
    elif num >= 1_000:
        return f"{sign}{num / 1_000:.1f}K"
    return f"{sign}{int(round(num))}"

def get_platform_color(platform):
    """Return platform brand color or default."""
    return PLATFORM_COLORS.get(platform, "#818CF8")

def apply_chart_theme(fig):
    """Apply consistent sleek dark aesthetic to Plotly figures (narrow-window friendly)."""
    fig.update_layout(
        template="plotly_dark",
        paper_bgcolor="rgba(15, 23, 42, 0.4)",
        plot_bgcolor="rgba(15, 23, 42, 0.4)",
        margin=dict(l=16, r=16, t=55, b=60),
        font=dict(family="Inter, system-ui, sans-serif", color="#CBD5E1", size=12),
        title=dict(x=0.01, xanchor="left", font=dict(size=14)),
        autosize=True,
        hoverlabel=dict(
            bgcolor="#1E293B",
            font_size=12,
            font_family="Inter, sans-serif"
        ),
        legend=dict(
            orientation="h",
            yanchor="top",
            y=-0.22,
            xanchor="center",
            x=0.5,
            bgcolor="rgba(0,0,0,0)"
        )
    )
    fig.update_xaxes(showgrid=True, gridcolor="rgba(255, 255, 255, 0.06)", zeroline=False, automargin=True)
    fig.update_yaxes(showgrid=True, gridcolor="rgba(255, 255, 255, 0.06)", zeroline=False, automargin=True)
    return fig

def flash(message, kind="success"):
    """Queue a one-shot message that survives an immediate st.rerun().

    Streamlit clears the page on every rerun, so a plain st.success() written
    right before st.rerun() would never be seen. Flashing it into session_state
    lets the next run display it, confirming that the background work finished.
    """
    st.session_state["flash_message"] = (kind, message)

def show_flash():
    """Render (and consume) any queued flash message at the top of the main area."""
    kind, message = st.session_state.pop("flash_message", (None, None))
    if kind in ("success", "info", "warning", "error"):
        getattr(st, kind)(message)

def compute_period_growth(group_df, target_days, min_gap_days=None, max_gap_days=None):
    """Compare the latest snapshot with the closest available snapshot ~target_days earlier.

    Handles missing exact dates by selecting the prior snapshot closest to
    (latest_date - target_days); equidistant ties prefer the earlier date.
    When min_gap_days / max_gap_days are provided, returns None if the closest
    available snapshot falls outside [min_gap_days, max_gap_days] (i.e. not enough
    matching history for that period).
    """
    g = group_df.sort_values('date').drop_duplicates(subset=['date'], keep='last')
    if len(g) < 2:
        return None

    latest_row = g.iloc[-1]
    latest_dt = latest_row['date']
    latest_f = int(latest_row['followers'])
    target_dt = latest_dt - pd.Timedelta(days=target_days)

    earlier = g[g['date'] < latest_dt].copy()
    if earlier.empty:
        return None

    earlier['dist_days'] = (earlier['date'] - target_dt).abs().dt.days
    ref_row = earlier.sort_values(['dist_days', 'date'], ascending=[True, True]).iloc[0]

    ref_dt = ref_row['date']
    ref_f = int(ref_row['followers'])
    days_gap = int((latest_dt - ref_dt).days)
    if min_gap_days is not None and days_gap < min_gap_days:
        return None
    if max_gap_days is not None and days_gap > max_gap_days:
        return None

    growth = latest_f - ref_f
    growth_pct = (growth / ref_f * 100.0) if ref_f > 0 else 0.0

    return {
        'ref_date': fmt_date(ref_dt),
        'ref_followers': ref_f,
        'growth': growth,
        'growth_pct': growth_pct,
        'days_gap': days_gap,
        'exact_match': (days_gap == target_days),
    }

def compute_7d_growth(group_df):
    """7-day growth vs closest available prior snapshot ~7 days earlier."""
    res = compute_period_growth(group_df, target_days=7)
    if res is None:
        return None
    return {
        'ref_date': res['ref_date'],
        'ref_followers': res['ref_followers'],
        'growth_7d': res['growth'],
        'growth_7d_pct': res['growth_pct'],
        'days_gap': res['days_gap'],
        'exact_match': res['exact_match'],
    }

def compute_30d_growth(group_df):
    """30-day growth vs closest available snapshot 20–45 days earlier (None if insufficient history)."""
    return compute_period_growth(group_df, target_days=30, min_gap_days=20, max_gap_days=45)

def generate_rule_based_insights(
    acc_summary_df,
    platform_agg,
    total_start_followers,
    total_current_followers,
    total_net_growth,
    overall_growth_pct,
    overall_daily_velocity,
    total_days_selected,
    best_surge_date,
    best_surge_val,
    start_date,
    end_date,
):
    """Generate deterministic, human-readable insight sentences strictly from computed metrics.

    Every insight includes an explicit `source` describing the exact calculation behind it.
    No LLM calls or hardcoded assumptions are used.
    """
    insights = []
    if acc_summary_df.empty:
        return insights

    window_str = f"{start_date.strftime('%b %d')}–{end_date.strftime('%b %d, %Y')}"

    # 1. Overall window summary
    direction = "grew" if total_net_growth > 0 else ("declined" if total_net_growth < 0 else "held flat")
    insights.append({
        "icon": "📌",
        "title": "Window Summary",
        "text": (
            f"Across {window_str} ({total_days_selected}d), monitored accounts {direction} from "
            f"{int(total_start_followers):,d} to {int(total_current_followers):,d} followers "
            f"({int(total_net_growth):+,d}, {float(overall_growth_pct):+.1f}%; "
            f"{float(overall_daily_velocity):+,.1f}/day)."
        ),
        "source": "net_growth, growth_pct, daily_velocity",
    })

    # 2. Fastest 30-day growth platform (only when valid 20–45d history exists)
    df_30d = acc_summary_df.dropna(subset=['growth_30d'])
    if not df_30d.empty:
        p30 = df_30d.groupby('platform').agg(
            growth_30d=('growth_30d', 'sum'),
            ref_30d=('ref_followers_30d', 'sum'),
            accounts=('username', 'count'),
            min_gap=('days_gap_30d', 'min'),
            max_gap=('days_gap_30d', 'max'),
        ).reset_index()
        p30 = p30[p30['ref_30d'] > 0].copy()
        if not p30.empty:
            p30['pct_30d'] = p30['growth_30d'] / p30['ref_30d'] * 100.0
            top30 = p30.loc[p30['pct_30d'].idxmax()]
            gap_txt = (
                f"{int(top30['min_gap'])}d lookback"
                if int(top30['min_gap']) == int(top30['max_gap'])
                else f"{int(top30['min_gap'])}–{int(top30['max_gap'])}d lookback"
            )
            lead_phrase = (
                f"{top30['platform']} has the fastest 30-day growth"
                if len(p30) > 1
                else f"{top30['platform']} posted 30-day growth of"
            )
            connector = " at " if len(p30) > 1 else " "
            insights.append({
                "icon": "🗓️",
                "title": "30-Day Growth Leader",
                "text": (
                    f"{lead_phrase}{connector}{float(top30['pct_30d']):+.1f}% "
                    f"({int(top30['growth_30d']):+,d} followers across {int(top30['accounts'])} account(s), {gap_txt})."
                ),
                "source": "sum(growth_30d) ÷ sum(ref_followers_30d)",
            })
    else:
        insights.append({
            "icon": "ℹ️",
            "title": "30-Day History Unavailable",
            "text": (
                "No account has a snapshot 20–45 days before its latest date in the active window, "
                "so 30-day growth insights are omitted."
            ),
            "source": "compute_30d_growth (20–45d window)",
        })

    # 3. 7-day momentum leader (only when prior snapshots exist)
    df_7d = acc_summary_df.dropna(subset=['growth_7d'])
    if not df_7d.empty:
        p7 = df_7d.groupby('platform').agg(
            growth_7d=('growth_7d', 'sum'),
            ref_7d=('ref_followers_7d', 'sum'),
            accounts=('username', 'count'),
            min_gap=('days_gap_7d', 'min'),
            max_gap=('days_gap_7d', 'max'),
        ).reset_index()
        p7 = p7[p7['ref_7d'] > 0].copy()
        if not p7.empty:
            p7['pct_7d'] = p7['growth_7d'] / p7['ref_7d'] * 100.0
            top7 = p7.loc[p7['pct_7d'].idxmax()]
            gap7_txt = (
                f"exact 7d"
                if int(top7['min_gap']) == 7 and int(top7['max_gap']) == 7
                else (
                    f"{int(top7['min_gap'])}d lookback"
                    if int(top7['min_gap']) == int(top7['max_gap'])
                    else f"{int(top7['min_gap'])}–{int(top7['max_gap'])}d lookback"
                )
            )
            lead7 = (
                f"{top7['platform']} leads 7-day momentum at "
                if len(p7) > 1
                else f"{top7['platform']} moved "
            )
            insights.append({
                "icon": "⚡",
                "title": "7-Day Momentum",
                "text": (
                    f"{lead7}{float(top7['pct_7d']):+.1f}% "
                    f"({int(top7['growth_7d']):+,d} followers, {gap7_txt})."
                ),
                "source": "sum(growth_7d) ÷ sum(ref_followers_7d)",
            })

    # 4. Dominant platform share
    if total_current_followers > 0 and not platform_agg.empty:
        dom = platform_agg.loc[platform_agg['current_followers'].idxmax()]
        dom_share = float(dom['current_followers']) / float(total_current_followers) * 100.0
        if len(platform_agg) > 1:
            concentration = "heavily concentrated" if dom_share >= 40.0 else "relatively distributed"
            insights.append({
                "icon": "🌐",
                "title": "Audience Concentration",
                "text": (
                    f"{dom['platform']} holds the largest share at {dom_share:.1f}% "
                    f"({int(dom['current_followers']):,d} of {int(total_current_followers):,d} followers); "
                    f"audience is {concentration}."
                ),
                "source": "platform latest_followers ÷ total_current_followers",
            })

    # 5. Biggest vs. Fastest account contrast
    if len(acc_summary_df) >= 2:
        biggest = acc_summary_df.loc[acc_summary_df['latest_followers'].idxmax()]
        fastest = acc_summary_df.loc[acc_summary_df['growth_pct'].idxmax()]
        largest_gain = acc_summary_df.loc[acc_summary_df['net_growth'].idxmax()]
        if (
            biggest['creator'] == fastest['creator']
            and biggest['platform'] == fastest['platform']
            and biggest['username'] == fastest['username']
        ):
            insights.append({
                "icon": "🏆",
                "title": "Size & Speed Leader",
                "text": (
                    f"{biggest['creator']} ({biggest['platform']}) leads in both audience size "
                    f"({int(biggest['latest_followers']):,d} followers) and relative growth ({float(biggest['growth_pct']):+.1f}%)."
                ),
                "source": "max(latest_followers) vs max(growth_pct)",
            })
        else:
            insights.append({
                "icon": "⚖️",
                "title": "Biggest ≠ Fastest",
                "text": (
                    f"{biggest['creator']} ({biggest['platform']}) is largest at {int(biggest['latest_followers']):,d} followers, "
                    f"while {fastest['creator']} ({fastest['platform']}) grew fastest by % ({float(fastest['growth_pct']):+.1f}%) "
                    f"and {largest_gain['creator']} ({largest_gain['platform']}) gained the most followers ({int(largest_gain['net_growth']):+,d})."
                ),
                "source": "max(latest_followers), max(growth_pct), max(net_growth)",
            })

    # 6. Declining / flat accounts watch
    declining = acc_summary_df[acc_summary_df['net_growth'] < 0]
    flat = acc_summary_df[acc_summary_df['net_growth'] == 0]
    if not declining.empty:
        worst = declining.loc[declining['net_growth'].idxmin()]
        insights.append({
            "icon": "⚠️",
            "title": "Declining Account Alert",
            "text": (
                f"{len(declining)} of {len(acc_summary_df)} account(s) lost followers in this window; "
                f"steepest drop was {worst['creator']} ({worst['platform']}) at {int(worst['net_growth']):+,d} "
                f"({float(worst['growth_pct']):+.1f}%)."
            ),
            "source": "count(net_growth < 0), min(net_growth)",
        })
    elif not flat.empty:
        insights.append({
            "icon": "📊",
            "title": "Flat Account Watch",
            "text": (
                f"No accounts declined, though {len(flat)} of {len(acc_summary_df)} account(s) had zero net change "
                f"in this window."
            ),
            "source": "count(net_growth == 0)",
        })
    else:
        insights.append({
            "icon": "✅",
            "title": "Broad-Based Growth",
            "text": f"All {len(acc_summary_df)} monitored account(s) posted positive net follower growth in this window.",
            "source": "all(net_growth > 0)",
        })

    # 7. Peak single-day surge vs average daily pace
    if best_surge_val > 0 and best_surge_date != "N/A":
        pace_note = ""
        if overall_daily_velocity > 0:
            mult = best_surge_val / overall_daily_velocity
            pace_note = f" — {mult:.1f}× the average daily pace ({overall_daily_velocity:+,.1f}/day)"
        insights.append({
            "icon": "🚀",
            "title": "Peak Surge Day",
            "text": f"Largest single-day jump occurred on {best_surge_date} ({int(best_surge_val):+,d} followers){pace_note}.",
            "source": "max(daily_net_gain) ÷ overall_daily_velocity",
        })

    return insights


# ---------------------------------------------------------
# 3. LOAD DATA & INITIAL VALIDATION
# ---------------------------------------------------------
try:
    with st.spinner("Loading follower snapshots from local database..."):
        raw_df = load_data_from_db()
except Exception as e:
    st.error(friendly_error(e, "Loading follower snapshots"))
    st.info(
        "FollowerScope could not read `followers_data.db`. Restore it from a backup, or move the "
        "file out of this folder and reload the page to start with a fresh database."
    )
    st.stop()

# Auto-seed trigger if database is completely empty
if len(raw_df) == 0:
    st.markdown("""
        <div style="background: linear-gradient(135deg, rgba(99, 102, 241, 0.15), rgba(15, 23, 42, 0.8));
                    border: 1px solid rgba(99, 102, 241, 0.3); border-radius: 16px; padding: 36px; text-align: center; margin: 40px 0;">
            <h2 style="color: #F8FAFC; margin-bottom: 8px;">🚀 Welcome to FollowerScope</h2>
            <p style="color: #94A3B8; font-size: 1.05rem; max-width: 620px; margin: 0 auto 24px auto;">
                Your analytics database is currently fresh and empty. You can instantly load rich multi-creator demonstration data (6 creators, 6 platforms, 90+ days) or generate customized datasets.
            </p>
        </div>
    """, unsafe_allow_html=True)

    # Show any queued confirmation (e.g. the DB was just cleared) before stopping
    show_flash()

    col_c1, col_c2, col_c3 = st.columns([1, 2, 1])
    with col_c2:
        if st.button("✨ Load Expanded Demo Dataset (6 Creators • 6 Platforms • 90+ Days)", use_container_width=True, type="primary"):
            try:
                with st.spinner("Seeding demo dataset into local SQLite database..."):
                    imported = seed_sample_data(clear_first=True)
            except Exception as e:
                st.error(friendly_error(e, "Loading the demo dataset"))
                st.info("Fix the reported problem and press the button again, or upload your own CSV in the ➕ Add Data tab.")
            else:
                if imported > 0:
                    flash(f"✨ Loaded {imported:,} historical snapshot records across Alice, Bob, Charlie, Diana, Evan, and Fiona!")
                    st.rerun()
                else:
                    st.error(
                        "The demo dataset could not be loaded: `data/sample_data.csv` is missing or has no data rows. "
                        "Upload a CSV in the ➕ Add Data tab instead."
                    )
    st.stop()

# Ensure datetime parsing & sorting
raw_df['date'] = pd.to_datetime(raw_df['date'], errors='coerce')
raw_df = raw_df.dropna(subset=['date'])
raw_df = raw_df.sort_values(by=['creator', 'platform', 'date']).reset_index(drop=True)

if raw_df.empty:
    st.error(
        "⚠️ **No records with usable dates were found in the database.** Snapshot dates must be real calendar "
        "dates written as YYYY-MM-DD (for example `2023-10-31`). Upload a corrected CSV or re-seed the demo "
        "data from the **➕ Add Data** tab."
    )
    st.stop()

# Detect whether the loaded database contains built-in sample/synthetic data
_SAMPLE_CREATOR_NAMES = {"alice", "bob", "charlie", "diana", "evan", "fiona", "george", "hannah"}
_db_pairs = set(zip(raw_df['creator'].astype(str).str.lower(), raw_df['platform'].astype(str).str.lower(), raw_df['username'].astype(str).str.lower()))
_sample_matching = {
    (c, p, u) for (c, p, u) in _db_pairs
    if c in _SAMPLE_CREATOR_NAMES and u == f"{c}_{p}"
}
if _db_pairs and len(_sample_matching) == len(_db_pairs):
    data_source_mode = "sample"
    data_source_badge = "🧪 SAMPLE / SYNTHETIC DATA"
    data_source_banner = (
        "🧪 **Demo / Synthetic Data** — You are viewing pre-built sample creator data "
        "(from `data/sample_data.csv` / `generate_data.py`) stored in local SQLite. "
        "**This is not live social media API data.** Import your own CSV or add accounts in **➕ Add Data**."
    )
elif _sample_matching:
    data_source_mode = "mixed"
    data_source_badge = "🧪 MIXED SAMPLE + LOCAL DATA"
    data_source_banner = (
        "🧪 **Mixed Sample & Local Data** — This database contains both built-in synthetic demo accounts "
        "and custom entries stored in local SQLite. **This is not live social media API data.**"
    )
else:
    data_source_mode = "local"
    data_source_badge = "💾 LOCAL SQLITE DATA"
    data_source_banner = (
        "💾 **Local Snapshot Data** — Loaded from your local SQLite database (`followers_data.db`). "
        "This dashboard is **not connected to live social media APIs**."
    )

# Prompt 1-click upgrade if existing database only has legacy small demo data (<= 300 records)
if len(raw_df) <= 300 and data_source_mode == "sample":
    up_c1, up_c2 = st.columns([3, 1])
    with up_c1:
        st.info(f"💡 **Rich Demo Dataset Available**: Currently showing legacy demo data ({len(raw_df)} records). An expanded dataset with 6 creators (Alice, Bob, Charlie, Diana, Evan, Fiona), 6 platforms, viral surges, and 90+ days of snapshots is ready.")
    with up_c2:
        if st.button("⚡ Upgrade to Rich Demo Dataset", type="primary", use_container_width=True):
            try:
                with st.spinner("Upgrading to expanded demo dataset..."):
                    imported = seed_sample_data(clear_first=True)
            except Exception as e:
                st.error(friendly_error(e, "Upgrading the demo dataset"))
                st.info("Fix the reported problem and press the button again.")
            else:
                if imported > 0:
                    flash(f"⚡ Loaded {imported:,} rich demo records — dashboard refreshed.")
                else:
                    flash("⚠️ Upgrade failed: data/sample_data.csv is missing or has no data rows.", kind="warning")
                st.rerun()


# ---------------------------------------------------------
# 4. SIDEBAR FILTERS & CONTROLS
# ---------------------------------------------------------
with st.sidebar:
    st.markdown("""
        <div style="display: flex; align-items: center; gap: 10px; margin-bottom: 16px;">
            <div style="background: #6366F1; width: 36px; height: 36px; border-radius: 8px; display: flex; align-items: center; justify-content: center; font-size: 20px;">📈</div>
            <div>
                <h3 style="margin: 0; padding: 0; font-size: 1.15rem; font-weight: 700; color: #F8FAFC;">FollowerScope</h3>
                <span style="font-size: 0.72rem; color: #94A3B8;">SOCIAL ANALYTICS</span>
            </div>
        </div>
    """, unsafe_allow_html=True)

    # Single badge style source reused by both the sidebar and page header
    data_source_badge_style = (
        "background: rgba(245, 158, 11, 0.16); color: #FCD34D; border: 1px solid rgba(245, 158, 11, 0.45);"
        if data_source_mode in ("sample", "mixed")
        else "background: rgba(99, 102, 241, 0.16); color: #A5B4FC; border: 1px solid rgba(99, 102, 241, 0.35);"
    )
    st.markdown(
        f'<div style="{data_source_badge_style} '
        f'border-radius:8px; padding:6px 10px; font-size:0.72rem; font-weight:700; letter-spacing:0.05em; '
        f'text-align:center; margin-bottom:14px;">{html.escape(data_source_badge)}</div>',
        unsafe_allow_html=True
    )

    st.markdown("#### 📅 Date Range Filter")
    
    # Date Range Presets
    min_available_date = raw_df['date'].min().date()
    max_available_date = raw_df['date'].max().date()
    total_days_span = (max_available_date - min_available_date).days

    preset_option = st.selectbox(
        "Quick Presets",
        ["All Time", "Last 7 Days", "Last 14 Days", "Last 30 Days", "Custom Range"],
        index=0
    )

    if preset_option == "Last 7 Days":
        default_start = max(min_available_date, max_available_date - timedelta(days=7))
        default_end = max_available_date
    elif preset_option == "Last 14 Days":
        default_start = max(min_available_date, max_available_date - timedelta(days=14))
        default_end = max_available_date
    elif preset_option == "Last 30 Days":
        default_start = max(min_available_date, max_available_date - timedelta(days=30))
        default_end = max_available_date
    else:
        default_start = min_available_date
        default_end = max_available_date

    date_selection = st.date_input(
        "Date Window",
        value=(default_start, default_end),
        min_value=min_available_date,
        max_value=max_available_date
    )

    if isinstance(date_selection, (tuple, list)):
        if len(date_selection) == 2:
            start_date, end_date = date_selection[0], date_selection[1]
        elif len(date_selection) == 1:
            start_date, end_date = date_selection[0], date_selection[0]
        else:
            start_date, end_date = min_available_date, max_available_date
    else:
        start_date, end_date = date_selection, date_selection

    st.divider()

    # Creators Selector with 'Select All' helper
    all_creators = sorted(raw_df['creator'].unique().tolist())
    st.markdown("#### 👤 Creators")
    select_all_creators = st.checkbox("Select All Creators", value=True)
    
    if select_all_creators:
        selected_creators = st.multiselect("Choose Creators", options=all_creators, default=all_creators)
    else:
        selected_creators = st.multiselect("Choose Creators", options=all_creators, default=[all_creators[0]] if all_creators else [])

    st.divider()

    # Platforms Selector with 'Select All' helper
    all_platforms = sorted(raw_df['platform'].unique().tolist())
    st.markdown("#### 🌐 Platforms")
    select_all_platforms = st.checkbox("Select All Platforms", value=True)
    
    if select_all_platforms:
        selected_platforms = st.multiselect("Choose Platforms", options=all_platforms, default=all_platforms)
    else:
        selected_platforms = st.multiselect("Choose Platforms", options=all_platforms, default=all_platforms[:2] if len(all_platforms) >= 2 else all_platforms)

    st.divider()
    st.caption(
        "🧭 **Quick Navigation:** Use the tabs at the top — "
        "**Overview** · **Growth** · **Compare Creators** · **Add Data** · **Raw Data** · **About**."
    )


# ---------------------------------------------------------
# 5. DATA FILTERING & ANALYTIC AGGREGATIONS
# ---------------------------------------------------------
filtered_df = raw_df[
    (raw_df['date'].dt.date >= start_date) & 
    (raw_df['date'].dt.date <= end_date) &
    (raw_df['creator'].isin(selected_creators)) &
    (raw_df['platform'].isin(selected_platforms))
].copy()

if filtered_df.empty:
    # Show any queued confirmation (e.g. "database cleared") before stopping
    show_flash()
    st.info("📭 **No snapshots match the current filters** — so there is nothing to chart yet.")
    st.markdown(
        "**What is selected right now**\n"
        f"- **Date window:** {start_date.strftime('%b %d, %Y')} → {end_date.strftime('%b %d, %Y')} "
        f"(the database holds snapshots from {min_available_date.strftime('%b %d, %Y')} "
        f"to {max_available_date.strftime('%b %d, %Y')})\n"
        f"- **Creators:** {', '.join(selected_creators) if selected_creators else 'none selected'}\n"
        f"- **Platforms:** {', '.join(selected_platforms) if selected_platforms else 'none selected'}"
    )
    st.markdown(
        "**What to do next**\n"
        "1. In the sidebar, set **Quick Presets** → *All Time* (or widen the Date Window) — your "
        "creators may simply have no snapshots inside the current range.\n"
        "2. Tick **Select All Creators** and **Select All Platforms** so nothing is filtered out.\n"
        "3. If a creator has never had a snapshot recorded, open the **➕ Add Data** tab and record "
        "one (or upload a CSV) — creators only appear in charts once they have data."
    )
    st.stop()

# Creators/platforms selected but with no rows inside this window would silently
# vanish from every chart — call that out so the omission is never confusing.
_creators_in_view = set(filtered_df['creator'])
_platforms_in_view = set(filtered_df['platform'])
_no_data_creators = [c for c in selected_creators if c not in _creators_in_view]
_no_data_platforms = [p for p in selected_platforms if p not in _platforms_in_view]
if _no_data_creators or _no_data_platforms:
    _absent_bits = []
    if _no_data_creators:
        _absent_bits.append(f"creator(s) **{', '.join(_no_data_creators)}**")
    if _no_data_platforms:
        _absent_bits.append(f"platform(s) **{', '.join(_no_data_platforms)}**")
    st.warning(
        f"⚠️ No snapshots found for the selected {' and '.join(_absent_bits)} between "
        f"{start_date.strftime('%b %d, %Y')} and {end_date.strftime('%b %d, %Y')} — they are left out "
        "of every chart below. **Next steps:** widen the date range (sidebar → Quick Presets → *All Time*), "
        "or record/upload their data from the **➕ Add Data** tab."
    )

# Also surface creators registered in SQLite that have 0 snapshots anywhere in the DB
_snapshotless_creators = [c for c in get_all_creators() if c not in set(raw_df['creator'])]
if _snapshotless_creators:
    st.info(
        f"🆕 **Creator(s) without snapshots yet:** {', '.join(_snapshotless_creators)}. "
        "They will appear in the sidebar and charts once you log at least one snapshot or import a CSV in **➕ Add Data**."
    )

# Prepare clean filtered CSV matching active filters (used in Sidebar & Data Studio)
export_cols = ['date', 'creator', 'platform', 'username', 'followers', 'following', 'posts']
export_df = filtered_df[[c for c in export_cols if c in filtered_df.columns]].copy()
export_df['date'] = export_df['date'].dt.strftime('%Y-%m-%d')
export_df = export_df.sort_values(['date', 'creator', 'platform', 'username']).reset_index(drop=True)
filtered_csv_bytes = export_df.to_csv(index=False).encode('utf-8')

_c_tag = (
    "".join(ch if ch.isalnum() else "_" for ch in selected_creators[0].lower()).strip("_") or "creator"
    if len(selected_creators) == 1
    else f"{len(selected_creators)}creators"
)
_p_tag = (
    "".join(ch if ch.isalnum() else "_" for ch in selected_platforms[0].lower()).strip("_") or "platform"
    if len(selected_platforms) == 1
    else f"{len(selected_platforms)}platforms"
)
export_filename = f"followerscope_{start_date}_to_{end_date}_{_c_tag}_{_p_tag}.csv"

with st.sidebar:
    st.divider()
    st.markdown("#### 💾 Export Current View")
    st.caption(
        f"{len(export_df):,} rows · {len(selected_creators)} creator(s) · "
        f"{len(selected_platforms)} platform(s) · {fmt_date(start_date)} → {fmt_date(end_date)}"
    )
    st.download_button(
        label="📥 Download Filtered CSV",
        data=filtered_csv_bytes,
        file_name=export_filename,
        mime="text/csv",
        use_container_width=True,
        key="sidebar_download_filtered_csv"
    )

# --- Granular Account-Level Metrics ---
# To avoid flawed summing across dates, we identify each account's earliest & latest values in the window
with st.spinner("Calculating growth metrics, rolling lookbacks, and insights..."):
    account_groups = filtered_df.groupby(['creator', 'platform', 'username'])

    account_summaries = []
    for (creator_name, platform_name, user_handle), group in account_groups:
        group_sorted = group.sort_values('date')
        earliest_row = group_sorted.iloc[0]
        latest_row = group_sorted.iloc[-1]
    
        earliest_f = earliest_row['followers']
        latest_f = latest_row['followers']
        net_growth = latest_f - earliest_f
        growth_pct = ((latest_f - earliest_f) / earliest_f * 100) if earliest_f > 0 else 0.0
    
        # Day count in window for velocity
        days_in_period = max(1, (latest_row['date'] - earliest_row['date']).days)
        daily_velocity = net_growth / days_in_period

        # 7-day and 30-day growth vs closest available prior snapshots
        g7 = compute_7d_growth(group_sorted)
        g30 = compute_30d_growth(group_sorted)
    
        account_summaries.append({
            'creator': creator_name,
            'platform': platform_name,
            'username': user_handle,
            'earliest_date': fmt_date(earliest_row['date']),
            'latest_date': fmt_date(latest_row['date']),
            'start_followers': earliest_f,
            'latest_followers': latest_f,
            'net_growth': net_growth,
            'growth_pct': growth_pct,
            'daily_velocity': daily_velocity,
            'ref_date_7d': g7['ref_date'] if g7 else None,
            'ref_followers_7d': g7['ref_followers'] if g7 else None,
            'growth_7d': g7['growth_7d'] if g7 else None,
            'growth_7d_pct': g7['growth_7d_pct'] if g7 else None,
            'days_gap_7d': g7['days_gap'] if g7 else None,
            'exact_7d_match': g7['exact_match'] if g7 else None,
            'ref_date_30d': g30['ref_date'] if g30 else None,
            'ref_followers_30d': g30['ref_followers'] if g30 else None,
            'growth_30d': g30['growth'] if g30 else None,
            'growth_30d_pct': g30['growth_pct'] if g30 else None,
            'days_gap_30d': g30['days_gap'] if g30 else None,
            'exact_30d_match': g30['exact_match'] if g30 else None,
            'latest_following': latest_row['following'],
            'latest_posts': latest_row['posts'],
            'ff_ratio': (latest_f / latest_row['following']) if latest_row['following'] > 0 else None,
            'followers_per_post': (latest_f / latest_row['posts']) if latest_row['posts'] > 0 else None,
            'peak_followers': group['followers'].max(),
            'lowest_followers': group['followers'].min()
        })

    acc_summary_df = pd.DataFrame(account_summaries)

# Portfolio-level 7-day and 30-day rolling summaries via shared helper
summary_7d = summarize_period_growth(acc_summary_df, "7d", target_days=7, wide_threshold=3)
has_7d_data = summary_7d["has_data"]
exact_7d_count = summary_7d["exact_count"]
approx_7d_count = summary_7d["approx_count"]
missing_7d_count = summary_7d["missing_count"]

# 30-day growth is shown ONLY when enough history exists (20–45d prior snapshot)
summary_30d = summarize_period_growth(acc_summary_df, "30d", target_days=30, wide_threshold=7)
has_30d_data = summary_30d["has_data"]
exact_30d_count = summary_30d["exact_count"]
approx_30d_count = summary_30d["approx_count"]
missing_30d_count = summary_30d["missing_count"]

# --- Executive Top-Level Totals ---
total_current_followers = acc_summary_df['latest_followers'].sum()
total_start_followers = acc_summary_df['start_followers'].sum()
total_net_growth = total_current_followers - total_start_followers
overall_growth_pct = safe_pct(total_net_growth, total_start_followers)
summary_csv_bytes = acc_summary_df.to_csv(index=False).encode('utf-8')
summary_export_filename = f"followerscope_summary_{start_date}_to_{end_date}_{_c_tag}_{_p_tag}.csv"

total_days_selected = max(1, (end_date - start_date).days)
overall_daily_velocity = total_net_growth / total_days_selected

# Dominant & Fastest Platforms
platform_agg = acc_summary_df.groupby('platform').agg(
    current_followers=('latest_followers', 'sum'),
    net_growth=('net_growth', 'sum'),
    start_followers=('start_followers', 'sum')
).reset_index()
platform_agg['growth_pct'] = platform_agg.apply(lambda r: safe_pct(r['net_growth'], r['start_followers']), axis=1)

top_platform_row = platform_agg.loc[platform_agg['current_followers'].idxmax()]
fastest_growing_row = platform_agg.loc[platform_agg['growth_pct'].idxmax()]

# Day-over-Day Daily Changes (Spike & Volatility Analysis)
daily_platform_df = filtered_df.groupby(['date', 'platform'])['followers'].sum().reset_index()
daily_total_df = filtered_df.groupby('date')['followers'].sum().reset_index().sort_values('date')
daily_total_df['daily_net_gain'] = daily_total_df['followers'].diff().fillna(0)
daily_total_df['7d_rolling_avg'] = daily_total_df['daily_net_gain'].rolling(window=7, min_periods=1).mean()

# Best performing surge day
if not daily_total_df[daily_total_df['daily_net_gain'] > 0].empty:
    best_surge_row = daily_total_df.loc[daily_total_df['daily_net_gain'].idxmax()]
    best_surge_date = best_surge_row['date'].strftime('%b %d, %Y')
    best_surge_val = int(best_surge_row['daily_net_gain'])
else:
    best_surge_date = "N/A"
    best_surge_val = 0


# ---------------------------------------------------------
# 6. HEADER & EXECUTIVE SCORECARD
# ---------------------------------------------------------
if data_source_mode in ("sample", "mixed"):
    st.warning(data_source_banner)
else:
    st.caption(data_source_banner)

# Surface any queued confirmation from a previous action (see flash()/show_flash())
show_flash()

header_col1, header_col2 = st.columns([3, 1])
with header_col1:
    creator_display_str = ", ".join(selected_creators) if len(selected_creators) <= 3 else f"{len(selected_creators)} Selected Creators"
    st.markdown(f"""
        <div style="margin-bottom: 20px;">
            <h1 class="hdr-title">
                FollowerScope
            </h1>
            <p style="margin: 4px 0 0 0; color: #94A3B8; font-size: 0.98rem;">
                Social audience analytics & growth tracking for <span style="color: #A5B4FC; font-weight: 600;">{html.escape(creator_display_str)}</span> 
                across <span style="color: #A5B4FC; font-weight: 600;">{len(selected_platforms)} social channels</span>.
            </p>
        </div>
    """, unsafe_allow_html=True)

with header_col2:
    st.markdown(
        f'<div class="hdr-badges">'
        f'<span class="badge-pill" style="{data_source_badge_style}">{html.escape(data_source_badge)}</span><br/>'
        f'<span class="badge-pill" style="margin-top:6px;">📅 {fmt_date(start_date)} → {fmt_date(end_date)}</span>'
        f'<div style="color: #64748B; font-size: 0.78rem; margin-top: 6px;">Window: {total_days_selected} Days · Local SQLite</div>'
        f'</div>',
        unsafe_allow_html=True
    )

st.markdown("#### 📊 Key Metrics")
kpi1, kpi2, kpi3, kpi4 = st.columns(4)
with kpi1:
    growth_symbol = "▲" if total_net_growth >= 0 else "▼"
    st.metric(
        label="Total Active Followers",
        value=fmt_count(total_current_followers),
        delta=f"{growth_symbol} {fmt_delta(total_net_growth)} ({fmt_pct(overall_growth_pct)})"
    )

with kpi2:
    st.metric(
        label="Daily Growth Velocity",
        value=f"{overall_daily_velocity:+,.1f} / day",
        delta=f"Over {total_days_selected} days"
    )

with kpi3:
    top_share = (top_platform_row['current_followers'] / total_current_followers * 100) if total_current_followers > 0 else 0.0
    st.metric(
        label="Dominant Platform",
        value=top_platform_row['platform'],
        delta=f"{fmt_count(top_platform_row['current_followers'])} ({fmt_pct(top_share, signed=False)} share)"
    )

with kpi4:
    st.metric(
        label="Fastest Growing Channel",
        value=fastest_growing_row['platform'],
        delta=f"{fmt_pct(fastest_growing_row['growth_pct'])} expansion"
    )

st.markdown("<div style='height: 10px;'></div>", unsafe_allow_html=True)
kpi5, kpi6, kpi7, kpi8 = st.columns(4)

with kpi5:
    valid_ratios = acc_summary_df['ff_ratio'].dropna()
    avg_ff = valid_ratios.mean() if not valid_ratios.empty else 0
    st.metric(
        label="Follower / Following Ratio",
        value=f"{avg_ff:.1f}x" if avg_ff > 0 else "N/A",
        delta="Audience Leverage Score"
    )

with kpi6:
    valid_fpp = acc_summary_df['followers_per_post'].dropna()
    avg_fpp = valid_fpp.mean() if not valid_fpp.empty else 0
    st.metric(
        label="Avg Followers / Post",
        value=fmt_count(avg_fpp) if avg_fpp > 0 else "N/A",
        delta="Content Authority Rate"
    )

with kpi7:
    st.metric(
        label="Peak Surge Date",
        value=best_surge_date,
        delta=f"{fmt_delta(best_surge_val)} peak single-day gain" if best_surge_val > 0 else "No single day spike"
    )

with kpi8:
    st.metric(
        label="Monitored Channels",
        value=f"{len(acc_summary_df)} Accounts",
        delta=f"{len(selected_creators)} Creators • {len(selected_platforms)} Platforms"
    )

# Explicitly defined Top Performer card (no vague "best" label)
st.markdown("<div style='height: 12px;'></div>", unsafe_allow_html=True)
with st.container(border=True):
    tp_col_left, tp_col_right = st.columns([1.2, 2.8])
    with tp_col_left:
        tp_criterion = st.radio(
            "Top Performer Metric",
            options=[
                "Absolute Follower Gain",
                "Relative Growth %",
                "Total Followers",
            ],
            index=0,
            horizontal=False,
            help="Defines exactly how the Top Performer account below is chosen within the selected date window."
        )

    tp_specs = {
        "Absolute Follower Gain": {
            "col": "net_growth",
            "formula": "Latest Followers − Start Followers",
            "description": "Account that gained the largest raw number of new followers in the selected date window.",
        },
        "Relative Growth %": {
            "col": "growth_pct",
            "formula": "(Latest − Start) ÷ Start × 100",
            "description": "Account with the highest percentage expansion relative to its starting follower count in the window.",
        },
        "Total Followers": {
            "col": "latest_followers",
            "formula": "Latest Snapshot Followers",
            "description": "Account with the largest current audience on its most recent snapshot in the selected date window.",
        },
    }

    tp_spec = tp_specs[tp_criterion]
    tp_max_val = acc_summary_df[tp_spec["col"]].max()
    tp_winners = acc_summary_df[acc_summary_df[tp_spec["col"]] == tp_max_val]
    tp_row = tp_winners.iloc[0]
    tp_tied_note = (
        f" • <em>Tied with {len(tp_winners) - 1} other account(s)</em>"
        if len(tp_winners) > 1 else ""
    )

    if tp_criterion == "Absolute Follower Gain":
        tp_headline_val = f"{int(tp_row['net_growth']):+,d} followers"
    elif tp_criterion == "Relative Growth %":
        tp_headline_val = f"{float(tp_row['growth_pct']):+.1f}%"
    else:
        tp_headline_val = f"{int(tp_row['latest_followers']):,d} followers"

    tp_color = get_platform_color(tp_row["platform"])
    tp_creator_esc = html.escape(str(tp_row["creator"]))
    tp_platform_esc = html.escape(str(tp_row["platform"]))
    tp_username_esc = html.escape(str(tp_row["username"]))

    with tp_col_right:
        # Single-line HTML avoids leading 4+ spaces, which CommonMark would render as a code block.
        tp_card_html = (
            f'<div style="background: linear-gradient(135deg, rgba(99, 102, 241, 0.16) 0%, rgba(15, 23, 42, 0.88) 100%); '
            f'border: 1px solid rgba(99, 102, 241, 0.45); border-left: 5px solid {tp_color}; border-radius: 12px; '
            f'padding: 16px 20px; box-shadow: 0 4px 20px rgba(0, 0, 0, 0.25);">'
            f'<div style="display: flex; justify-content: space-between; align-items: flex-start; flex-wrap: wrap; gap: 8px;">'
            f'<div>'
            f'<div style="font-size: 0.72rem; font-weight: 700; letter-spacing: 0.08em; text-transform: uppercase; color: #A5B4FC;">'
            f'🏅 TOP PERFORMER — BY {html.escape(tp_criterion.upper())}</div>'
            f'<div style="font-size: 1.55rem; font-weight: 800; color: #F8FAFC; margin-top: 4px;">'
            f'{tp_creator_esc} · {tp_platform_esc} '
            f'<span style="font-size: 0.95rem; font-weight: 500; color: #94A3B8;">(@{tp_username_esc})</span></div>'
            f'</div>'
            f'<div style="text-align: right;">'
            f'<div style="font-size: 1.55rem; font-weight: 800; color: #6EE7B7;">{tp_headline_val}</div>'
            f'<div style="font-size: 0.76rem; color: #94A3B8;">{tp_row["earliest_date"]} → {tp_row["latest_date"]}{tp_tied_note}</div>'
            f'</div></div>'
            f'<div style="margin-top: 10px; padding-top: 10px; border-top: 1px solid rgba(255, 255, 255, 0.08); font-size: 0.84rem; color: #CBD5E1;">'
            f'<strong style="color: #E2E8F0;">Definition:</strong> {html.escape(tp_spec["description"])}<br/>'
            f'<strong style="color: #E2E8F0;">Formula:</strong> <code>{html.escape(tp_spec["formula"])}</code>'
            f' &nbsp;|&nbsp; Start: {int(tp_row["start_followers"]):,d}'
            f' &nbsp;|&nbsp; Latest: {int(tp_row["latest_followers"]):,d}'
            f' &nbsp;|&nbsp; Net Gain: {int(tp_row["net_growth"]):+,d}'
            f' &nbsp;|&nbsp; Growth: {float(tp_row["growth_pct"]):+.1f}%'
            f'</div></div>'
        )
        st.markdown(tp_card_html, unsafe_allow_html=True)

# 7-Day & 30-Day Rolling Lookbacks grouped cleanly
st.markdown("<div style='height: 12px;'></div>", unsafe_allow_html=True)
st.markdown("#### ⏱️ Rolling Lookbacks (7-Day & 30-Day)")
with st.container(border=True):
    render_lookback_strip(
        summary_7d,
        period_label="7-Day",
        target_days=7,
        wide_threshold=3,
        gap_title="Actual Lookback Gap Used",
        missing_delta=f"{missing_7d_count} account(s) without prior data",
    )

    # 30-Day Growth strip (rendered ONLY when enough history exists: 20–45d prior snapshot)
    if has_30d_data:
        st.markdown("<div style='height: 10px;'></div>", unsafe_allow_html=True)
        render_lookback_strip(
            summary_30d,
            period_label="30-Day",
            target_days=30,
            wide_threshold=7,
            gap_title="Actual 30d Lookback Gap Used",
            missing_delta=f"{missing_30d_count} account(s) skipped (<20d / >45d)",
            range_note=" (20–45d)",
        )
    else:
        st.caption("ℹ️ 30-day growth is hidden because no account has a snapshot between 20 and 45 days before its latest date in this window.")

# Rule-based computed insights (deterministic, zero LLM)
computed_insights = generate_rule_based_insights(
    acc_summary_df=acc_summary_df,
    platform_agg=platform_agg,
    total_start_followers=total_start_followers,
    total_current_followers=total_current_followers,
    total_net_growth=total_net_growth,
    overall_growth_pct=overall_growth_pct,
    overall_daily_velocity=overall_daily_velocity,
    total_days_selected=total_days_selected,
    best_surge_date=best_surge_date,
    best_surge_val=best_surge_val,
    start_date=start_date,
    end_date=end_date,
)
if computed_insights:
    with st.expander(f"💡 Key Insights (Rule-Based • {len(computed_insights)} computed takeaways)", expanded=True):
        ins_cols = st.columns(2)
        for idx, ins in enumerate(computed_insights):
            with ins_cols[idx % 2]:
                card_html = (
                    '<div style="background: rgba(30, 41, 59, 0.55); border: 1px solid rgba(255, 255, 255, 0.08); '
                    'border-left: 3px solid #6366F1; border-radius: 10px; padding: 10px 14px; margin-bottom: 10px;">'
                    f'<div style="font-size: 0.72rem; font-weight: 700; text-transform: uppercase; '
                    f'letter-spacing: 0.06em; color: #A5B4FC;">{ins["icon"]} {html.escape(ins["title"])}</div>'
                    f'<div style="font-size: 0.88rem; color: #E2E8F0; margin-top: 3px;">{html.escape(ins["text"])}</div>'
                    f'<div style="font-size: 0.72rem; color: #64748B; margin-top: 4px;">'
                    f'Calculated from: <code>{html.escape(ins["source"])}</code></div>'
                    '</div>'
                )
                st.markdown(card_html, unsafe_allow_html=True)

st.divider()

# ---------------------------------------------------------
# 7. MULTI-TAB DASHBOARD SUITE
# ---------------------------------------------------------
tab_overview, tab_trends, tab_comparison, tab_studio, tab_raw, tab_about = st.tabs([
    "📊 Overview",
    "📈 Growth",
    "⚔️ Compare Creators",
    "➕ Add Data",
    "🗂️ Raw Data",
    "ℹ️ About"
])

# =========================================================
# TAB 1: EXECUTIVE OVERVIEW
# =========================================================
with tab_overview:
    st.markdown("### 🌐 Cross-Channel Audience Footprint")
    
    # Row 1: Line Chart + Platform Share Donut
    c_left, c_right = st.columns([2, 1])
    
    with c_left:
        # Multi-Platform Historical Trajectory with rich, uncluttered hover details
        platform_time_df = (
            filtered_df.groupby(['date', 'platform'])
            .agg(
                followers=('followers', 'sum'),
                creators_list=('creator', lambda s: ", ".join(sorted(s.unique())) if s.nunique() <= 3 else f"{s.nunique()} creators")
            )
            .reset_index()
            .sort_values(['platform', 'date'])
        )
        platform_time_df['prev_followers'] = platform_time_df.groupby('platform')['followers'].shift(1)
        platform_time_df['change_str'] = platform_time_df.apply(
            lambda r: format_change_str(r['followers'], r['prev_followers']),
            axis=1
        )
        platform_time_df['followers_str'] = platform_time_df['followers'].apply(lambda x: f"{int(x):,d}")
        platform_time_df['date_str'] = platform_time_df['date'].dt.strftime('%b %d, %Y')

        if platform_time_df['date'].nunique() < 2:
            st.info(
                "📈 **Not enough dates for a trajectory chart** (only 1 snapshot date in the active window). "
                "Widen the **Date Window** in the sidebar or log another snapshot in **➕ Add Data**."
            )
        else:
            fig_time = px.line(
                platform_time_df,
                x='date',
                y='followers',
                color='platform',
                color_discrete_map=PLATFORM_COLORS,
                markers=True,
                custom_data=['platform', 'creators_list', 'date_str', 'followers_str', 'change_str'],
                title="Follower Trajectory by Platform"
            )
            fig_time.update_traces(
                line=dict(width=3),
                marker=dict(size=6),
                hovertemplate=(
                    "<b>%{customdata[0]}</b> · %{customdata[1]}<br>"
                    "Date: %{customdata[2]}<br>"
                    "Followers: <b>%{customdata[3]}</b><br>"
                    "Change: %{customdata[4]}"
                    "<extra></extra>"
                )
            )
            apply_chart_theme(fig_time)
            fig_time.update_layout(yaxis_title="Follower Count", xaxis_title="Date")
            st.plotly_chart(fig_time, use_container_width=True)

    with c_right:
        # Use hovertext instead of customdata because px.pie indexes customdata differently across Plotly 5 and 6.
        if platform_agg['current_followers'].sum() <= 0:
            st.info(
                "🍩 **Audience Share unavailable** — selected accounts currently have 0 followers. "
                "Log a snapshot with > 0 followers in **➕ Add Data** to chart platform share."
            )
        else:
            donut_df = platform_agg.copy()
            donut_df['share_str'] = donut_df['current_followers'].apply(
                lambda x: f"{x / total_current_followers * 100:.1f}%" if total_current_followers > 0 else "0.0%"
            )
            donut_df['followers_str'] = donut_df['current_followers'].apply(lambda x: f"{int(x):,d}")
            donut_df['growth_str'] = donut_df.apply(
                lambda r: f"{int(r['net_growth']):+,d} ({float(r['growth_pct']):+.1f}%)", axis=1
            )
            donut_df['latest_date_str'] = end_date.strftime('%b %d, %Y')

            donut_hover = [
                f"<b>{r['platform']}</b><br>"
                f"As of: {r['latest_date_str']}<br>"
                f"Followers: <b>{r['followers_str']}</b> ({r['share_str']})<br>"
                f"Period Growth: {r['growth_str']}"
                for _, r in donut_df.iterrows()
            ]
            fig_donut = px.pie(
                donut_df,
                names='platform',
                values='current_followers',
                color='platform',
                color_discrete_map=PLATFORM_COLORS,
                hole=0.55,
                title="Audience Share by Platform"
            )
            fig_donut.update_traces(
                textposition='inside',
                textinfo='percent+label',
                hovertext=donut_hover,
                hoverinfo='text'
            )
            apply_chart_theme(fig_donut)
            st.plotly_chart(fig_donut, use_container_width=True)

    st.divider()
    # Row 2: Cumulative Area Growth & Performance Matrix
    c_area, c_matrix = st.columns([1, 1])
    
    with c_area:
        # Stacked Area Audience Expansion
        if platform_time_df['date'].nunique() < 2:
            st.info(
                "📊 **Cumulative Expansion needs ≥ 2 snapshot dates.** "
                "Expand the Date Window in the sidebar or add another snapshot in **➕ Add Data**."
            )
        else:
            fig_area = px.area(
                platform_time_df,
                x='date',
                y='followers',
                color='platform',
                color_discrete_map=PLATFORM_COLORS,
                custom_data=['platform', 'creators_list', 'date_str', 'followers_str', 'change_str'],
                title="Cumulative Ecosystem Expansion"
            )
            fig_area.update_traces(
                hovertemplate=(
                    "<b>%{customdata[0]}</b> · %{customdata[1]}<br>"
                    "Date: %{customdata[2]}<br>"
                    "Followers: <b>%{customdata[3]}</b><br>"
                    "Change: %{customdata[4]}"
                    "<extra></extra>"
                )
            )
            apply_chart_theme(fig_area)
            fig_area.update_layout(yaxis_title="Combined Followers", xaxis_title="Date")
            st.plotly_chart(fig_area, use_container_width=True)

    with c_matrix:
        # Platform Performance Summary Table
        st.markdown("<h4 style='color: #F8FAFC; margin-bottom: 8px;'>Platform Growth Scorecard</h4>", unsafe_allow_html=True)
        display_platform_df = platform_agg.copy()
        if total_current_followers > 0:
            display_platform_df['Audience Share'] = (display_platform_df['current_followers'] / total_current_followers * 100).apply(lambda x: fmt_pct(x, signed=False))
        else:
            display_platform_df['Audience Share'] = "0.0%"
        display_platform_df['Growth Rate'] = display_platform_df['growth_pct'].apply(fmt_pct)
        display_platform_df['Net Gained'] = display_platform_df['net_growth'].apply(fmt_delta)
        display_platform_df['Current Followers'] = display_platform_df['current_followers'].apply(fmt_count)
        display_platform_df = display_platform_df[['platform', 'Current Followers', 'Net Gained', 'Growth Rate', 'Audience Share']]
        display_platform_df.columns = ['Platform', 'Current Followers', 'Net Gained', 'Growth %', 'Share']
        
        st.dataframe(display_platform_df, hide_index=True, use_container_width=True)


# =========================================================
# TAB 2: VELOCITY & MILESTONE FORECASTING
# =========================================================
with tab_trends:
    st.markdown("### 🚀 Momentum, Volatility & Milestone Trajectory")

    # Day-over-Day Net Follower Gain with 7-Day Rolling Trend
    dod_df = daily_total_df.copy()
    dod_df['date_str'] = dod_df['date'].dt.strftime('%b %d, %Y')
    dod_df['prev_total'] = dod_df['followers'].shift(1)
    dod_df['change_str'] = dod_df.apply(
        lambda r: format_change_str(r['followers'], r['prev_total']),
        axis=1
    )
    dod_df['total_str'] = dod_df['followers'].apply(lambda x: f"{int(x):,d}")
    dod_df['avg_str'] = dod_df['7d_rolling_avg'].apply(lambda x: f"{float(x):+,.1f} / day")
    dod_scope = html.escape(", ".join(selected_creators) if len(selected_creators) <= 3 else f"{len(selected_creators)} creators")

    if len(dod_df) < 2:
        st.info(
            "📈 **Day-over-Day Momentum needs ≥ 2 snapshot dates.** "
            "Widen the Date Window in the sidebar or record another snapshot in **➕ Add Data**."
        )
    else:
        fig_dod = go.Figure()
        
        bar_colors = ["#10B981" if val >= 0 else "#EF4444" for val in dod_df['daily_net_gain']]
        fig_dod.add_trace(go.Bar(
            x=dod_df['date'],
            y=dod_df['daily_net_gain'],
            name="Net Daily Change",
            marker_color=bar_colors,
            opacity=0.85,
            customdata=np.stack([dod_df['date_str'], dod_df['change_str'], dod_df['total_str']], axis=-1),
            hovertemplate=(
                f"<b>Net Daily Change</b> · {dod_scope}<br>"
                "Date: %{customdata[0]}<br>"
                "Change: <b>%{customdata[1]}</b><br>"
                "Total Followers: %{customdata[2]}"
                "<extra></extra>"
            )
        ))
        
        fig_dod.add_trace(go.Scatter(
            x=dod_df['date'],
            y=dod_df['7d_rolling_avg'],
            name="7-Day Rolling Trend",
            line=dict(color="#F59E0B", width=3),
            customdata=np.stack([dod_df['date_str'], dod_df['avg_str'], dod_df['total_str']], axis=-1),
            hovertemplate=(
                f"<b>7-Day Rolling Avg</b> · {dod_scope}<br>"
                "Date: %{customdata[0]}<br>"
                "Avg Change: <b>%{customdata[1]}</b><br>"
                "Total Followers: %{customdata[2]}"
                "<extra></extra>"
            )
        ))
        
        fig_dod.update_layout(title="Day-over-Day Follower Change & Momentum (7-Day Average)")
        apply_chart_theme(fig_dod)
        fig_dod.update_layout(yaxis_title="Net New Followers", xaxis_title="Date")
        st.plotly_chart(fig_dod, use_container_width=True)

    st.divider()
    # Milestone Projection Module
    st.markdown("#### 🎯 Next Milestone & Surge Highlights")
    st.markdown("Forecast calculated based on current daily velocity across the selected date window.")

    col_proj1, col_proj2 = st.columns([1, 1])

    with col_proj1:
        # Determine logical milestones for the combined audience
        current_sum = total_current_followers
        if current_sum < 10_000:
            step = 2_000
        elif current_sum < 50_000:
            step = 5_000
        elif current_sum < 200_000:
            step = 25_000
        else:
            step = 100_000
            
        next_target = ((current_sum // step) + 1) * step
        prev_target = next_target - step
        remaining = next_target - current_sum
        progress = max(0.0, min(1.0, (current_sum - prev_target) / (next_target - prev_target)))

        if overall_daily_velocity > 0:
            days_to_target = int(remaining / overall_daily_velocity)
            if days_to_target <= 36500:
                est_date = (datetime.now().date() + timedelta(days=days_to_target)).strftime('%B %d, %Y')
                velocity_note = f"At current velocity (+{overall_daily_velocity:.1f}/day), expected on <strong>{est_date}</strong> ({days_to_target} days)."
            else:
                velocity_note = f"At current velocity (+{overall_daily_velocity:.2f}/day), over 100 years remaining."
        else:
            days_to_target = None
            velocity_note = "Growth is currently flat or negative. Increase channel momentum to forecast arrival."

        st.markdown(f"""
            <div style="background: rgba(30, 41, 59, 0.6); padding: 20px; border-radius: 12px; border: 1px solid rgba(255,255,255,0.08);">
                <div style="color: #94A3B8; font-size: 0.85rem; font-weight: 600;">UPCOMING AUDIENCE MILESTONE</div>
                <div style="font-size: 1.8rem; font-weight: 800; color: #6366F1; margin: 4px 0;">{next_target:,} Followers</div>
                <div style="color: #E2E8F0; margin-bottom: 12px;">{remaining:,} followers remaining to cross this threshold.</div>
                <div style="color: #CBD5E1; font-size: 0.9rem;">{velocity_note}</div>
            </div>
        """, unsafe_allow_html=True)
        st.progress(progress)

    with col_proj2:
        # Top 3 Surge Days Table
        st.markdown("<div style='font-size: 0.85rem; font-weight: 600; color: #94A3B8; text-transform: uppercase;'>Viral Spikes & Top Surge Days</div>", unsafe_allow_html=True)
        top_spikes = daily_total_df[daily_total_df['daily_net_gain'] > 0].nlargest(4, 'daily_net_gain')[['date', 'daily_net_gain']]
        if not top_spikes.empty:
            top_spikes_display = top_spikes.copy()
            top_spikes_display['Date'] = top_spikes_display['date'].apply(fmt_date)
            top_spikes_display['Followers Gained'] = top_spikes_display['daily_net_gain'].apply(fmt_delta)
            top_spikes_display = top_spikes_display[['Date', 'Followers Gained']]
            st.dataframe(top_spikes_display, hide_index=True, use_container_width=True)
        else:
            st.info("No single positive surge days recorded.")

    st.divider()
    # Per-Account 7-Day Growth Breakdown (closest available date handling)
    st.markdown("#### 📅 7-Day Growth by Account (Closest Available Date)")
    g7_table = build_lookback_table(acc_summary_df, "7d", target_days=7, wide_threshold=3, include_missing=True)
    st.dataframe(g7_table, hide_index=True, use_container_width=True)
    if approx_7d_count > 0:
        st.caption(
            f"ℹ️ Handled missing exact dates: {approx_7d_count} account(s) did not have a snapshot exactly 7 days earlier, "
            f"so the closest prior date was used (equidistant ties pick the earlier date). "
            f"{exact_7d_count} account(s) matched exactly 7 days."
        )
    elif has_7d_data:
        st.caption("✅ All accounts matched an exact 7-day-earlier snapshot.")

    # Per-Account 30-Day Growth Breakdown (rendered ONLY when enough history exists)
    if has_30d_data:
        st.markdown("#### 🗓️ 30-Day Growth by Account (Closest Available Date, 20–45d)")
        g30_table = build_lookback_table(acc_summary_df, "30d", target_days=30, wide_threshold=7, include_missing=False)
        st.dataframe(g30_table, hide_index=True, use_container_width=True)
        if approx_30d_count > 0 or missing_30d_count > 0:
            st.caption(
                f"ℹ️ Handled missing exact dates: {approx_30d_count} account(s) used the closest snapshot 20–45 days earlier "
                f"({exact_30d_count} exact 30d). "
                + (f"{missing_30d_count} account(s) without a 20–45d prior snapshot were omitted." if missing_30d_count > 0 else "")
            )
        else:
            st.caption("✅ All accounts matched an exact 30-day-earlier snapshot.")
    else:
        st.caption("ℹ️ 30-day growth table is hidden because no account has a snapshot between 20 and 45 days before its latest date in the selected window.")


# =========================================================
# TAB 3: CREATOR BENCHMARK & COMPARISON
# =========================================================
with tab_comparison:
    st.markdown("### ⚔️ Side-by-Side Creator Benchmarking")
    
    if len(selected_creators) < 2:
        st.info("💡 You currently have 1 creator selected. Select 2 or more creators from the sidebar filter to enable comparative benchmarking!")
    elif filtered_df['creator'].nunique() < 2:
        _with_data = sorted(filtered_df['creator'].unique().tolist())
        st.info(
            f"💡 Only **{', '.join(_with_data)}** has snapshots in this date window — the comparison "
            "charts below will show just that creator. **Next steps:** set the sidebar Quick Presets to "
            "*All Time* (or widen the Date Window), or record/upload snapshots for the other selected "
            "creators in the **➕ Add Data** tab."
        )
    
    # Creator Aggregate Performance (Accurately comparing LATEST snapshots per creator)
    creator_summary = acc_summary_df.groupby('creator').agg(
        total_followers=('latest_followers', 'sum'),
        start_followers=('start_followers', 'sum'),
        net_growth=('net_growth', 'sum'),
        accounts_count=('platform', 'count')
    ).reset_index()
    creator_summary['growth_rate'] = (creator_summary['net_growth'] / creator_summary['start_followers'] * 100).replace([np.inf, -np.inf], 0).fillna(0)
    creator_summary['daily_velocity'] = creator_summary['net_growth'] / total_days_selected

    creator_summary['followers_str'] = creator_summary['total_followers'].apply(lambda x: f"{int(x):,d}")
    creator_summary['start_str'] = creator_summary['start_followers'].apply(lambda x: f"{int(x):,d}")
    creator_summary['growth_str'] = creator_summary.apply(
        lambda r: f"{int(r['net_growth']):+,d} ({float(r['growth_rate']):+.1f}%)", axis=1
    )
    creator_summary['platforms_str'] = creator_summary['creator'].map(
        acc_summary_df.groupby('creator')['platform'].apply(lambda s: ", ".join(sorted(s.unique())))
    )
    window_label = f"{start_date.strftime('%b %d')} – {end_date.strftime('%b %d, %Y')}"

    col_bench1, col_bench2 = st.columns(2)

    with col_bench1:
        # Latest Audience Head-to-Head
        fig_creators = px.bar(
            creator_summary,
            x='creator',
            y='total_followers',
            color='creator',
            text_auto='.2s',
            custom_data=['creator', 'platforms_str', 'followers_str', 'growth_str'],
            title="Total Active Followers by Creator (Latest Snapshot)"
        )
        fig_creators.update_traces(
            hovertemplate=(
                "<b>%{customdata[0]}</b><br>"
                "Platforms: %{customdata[1]}<br>"
                f"Window: {window_label}<br>"
                "Latest Followers: <b>%{customdata[2]}</b><br>"
                "Period Growth: %{customdata[3]}"
                "<extra></extra>"
            )
        )
        apply_chart_theme(fig_creators)
        fig_creators.update_layout(yaxis_title="Followers", xaxis_title="Creator")
        st.plotly_chart(fig_creators, use_container_width=True)

    with col_bench2:
        # Net Follower Growth Head-to-Head
        fig_growth_c = px.bar(
            creator_summary,
            x='creator',
            y='net_growth',
            color='creator',
            text_auto=True,
            custom_data=['creator', 'platforms_str', 'growth_str', 'start_str', 'followers_str'],
            title="Net Followers Gained in Selected Window"
        )
        fig_growth_c.update_traces(
            hovertemplate=(
                "<b>%{customdata[0]}</b><br>"
                "Platforms: %{customdata[1]}<br>"
                f"Window: {window_label}<br>"
                "Net Growth: <b>%{customdata[2]}</b><br>"
                "Start → Latest: %{customdata[3]} → %{customdata[4]}"
                "<extra></extra>"
            )
        )
        apply_chart_theme(fig_growth_c)
        fig_growth_c.update_layout(yaxis_title="Net Gain", xaxis_title="Creator")
        st.plotly_chart(fig_growth_c, use_container_width=True)

    st.divider()
    # Interactive Creator × Platform Comparison Heatmap
    st.markdown("#### 🔥 Creator × Platform Comparison Heatmap")
    heatmap_metric = st.radio(
        "Heatmap Cell Metric",
        options=["Growth %", "Current Followers", "Net Gain (Absolute)"],
        index=0,
        horizontal=True,
        help="Switch cells between relative Growth %, Current Followers, or absolute Net Gain to spot strong and weak creator–platform combinations."
    )

    # Aggregate properly per (creator, platform) so multiple accounts on one platform combine cleanly
    hm_agg = acc_summary_df.groupby(['creator', 'platform']).agg(
        start_followers=('start_followers', 'sum'),
        latest_followers=('latest_followers', 'sum'),
        net_growth=('net_growth', 'sum')
    ).reset_index()
    hm_agg['growth_pct'] = np.where(
        hm_agg['start_followers'] > 0,
        hm_agg['net_growth'] / hm_agg['start_followers'] * 100.0,
        0.0
    )

    hm_creators = sorted(hm_agg['creator'].unique().tolist())
    hm_platforms = (
        hm_agg.groupby('platform')['latest_followers'].sum()
        .sort_values(ascending=False).index.tolist()
    )

    if heatmap_metric == "Growth %":
        hm_val_col = "growth_pct"
        hm_title = "Growth % by Creator × Platform (Selected Window)"
        hm_colorbar_title = "Growth %"
        hm_has_neg = (hm_agg['growth_pct'] < 0).any()
        hm_colorscale = (
            [[0.0, "#EF4444"], [0.5, "#1E293B"], [1.0, "#10B981"]]
            if hm_has_neg
            else [[0.0, "#1E293B"], [0.45, "#6366F1"], [1.0, "#10B981"]]
        )
        hm_zmid = 0 if hm_has_neg else None
    elif heatmap_metric == "Current Followers":
        hm_val_col = "latest_followers"
        hm_title = "Current Followers by Creator × Platform (Latest Snapshot)"
        hm_colorbar_title = "Followers"
        hm_colorscale = [[0.0, "#1E293B"], [0.5, "#6366F1"], [1.0, "#06B6D4"]]
        hm_zmid = None
    else:
        hm_val_col = "net_growth"
        hm_title = "Net Followers Gained by Creator × Platform (Selected Window)"
        hm_colorbar_title = "Net Gain"
        hm_has_neg = (hm_agg['net_growth'] < 0).any()
        hm_colorscale = (
            [[0.0, "#EF4444"], [0.5, "#1E293B"], [1.0, "#10B981"]]
            if hm_has_neg
            else [[0.0, "#1E293B"], [0.45, "#6366F1"], [1.0, "#10B981"]]
        )
        hm_zmid = 0 if hm_has_neg else None

    hm_lookup = {
        (r['creator'], r['platform']): r
        for _, r in hm_agg.iterrows()
    }

    z_matrix, text_matrix, hover_matrix = [], [], []
    for c in hm_creators:
        z_row, t_row, h_row = [], [], []
        for p in hm_platforms:
            rec = hm_lookup.get((c, p))
            if rec is None:
                z_row.append(np.nan)
                t_row.append("—")
                h_row.append(f"<b>{c} · {p}</b><br>No monitored account")
            else:
                val = float(rec[hm_val_col])
                z_row.append(val)
                if heatmap_metric == "Growth %":
                    t_row.append(fmt_pct(val))
                elif heatmap_metric == "Current Followers":
                    t_row.append(fmt_count(val))
                else:
                    t_row.append(fmt_delta(val))
                h_row.append(
                    f"<b>{c} · {p}</b><br>"
                    f"Current: {int(rec['latest_followers']):,d}<br>"
                    f"Start: {int(rec['start_followers']):,d}<br>"
                    f"Net Gain: {int(rec['net_growth']):+,d}<br>"
                    f"Growth: {float(rec['growth_pct']):+.1f}%"
                )
        z_matrix.append(z_row)
        text_matrix.append(t_row)
        hover_matrix.append(h_row)

    hm_kwargs = dict(
        z=z_matrix,
        x=hm_platforms,
        y=hm_creators,
        text=text_matrix,
        texttemplate="%{text}",
        textfont=dict(size=12, color="#F8FAFC"),
        hovertext=hover_matrix,
        hoverinfo="text",
        colorscale=hm_colorscale,
        colorbar=dict(title=hm_colorbar_title),
        xgap=4,
        ygap=4,
    )
    if hm_zmid is not None:
        hm_kwargs["zmid"] = hm_zmid

    fig_heatmap = go.Figure(data=go.Heatmap(**hm_kwargs))
    apply_chart_theme(fig_heatmap)
    fig_heatmap.update_layout(
        title=dict(text=hm_title, x=0.01, xanchor="left", y=0.97),
        height=max(340, 130 + 52 * len(hm_creators)),
        margin=dict(l=20, r=20, t=90, b=20),
        xaxis=dict(side="top", title="Platform", showgrid=False),
        yaxis=dict(autorange="reversed", title="Creator", showgrid=False),
    )
    st.plotly_chart(fig_heatmap, use_container_width=True)

    # Highlight strongest / weakest combinations and coverage gaps
    hm_best_row = hm_agg.loc[hm_agg[hm_val_col].idxmax()]
    hm_worst_row = hm_agg.loc[hm_agg[hm_val_col].idxmin()]
    total_possible_cells = len(hm_creators) * len(hm_platforms)
    missing_cells = total_possible_cells - len(hm_agg)

    def _fmt_hm_val(val):
        if heatmap_metric == "Growth %":
            return fmt_pct(val)
        elif heatmap_metric == "Current Followers":
            return fmt_count(val)
        return fmt_delta(val)

    hm_i1, hm_i2, hm_i3 = st.columns(3)
    with hm_i1:
        st.metric(
            label=f"Strongest Combo ({heatmap_metric})",
            value=f"{hm_best_row['creator']} · {hm_best_row['platform']}",
            delta=_fmt_hm_val(hm_best_row[hm_val_col])
        )
    with hm_i2:
        st.metric(
            label=f"Weakest Combo ({heatmap_metric})",
            value=f"{hm_worst_row['creator']} · {hm_worst_row['platform']}",
            delta=_fmt_hm_val(hm_worst_row[hm_val_col])
        )
    with hm_i3:
        st.metric(
            label="Platform Coverage Gaps",
            value=f"{missing_cells} missing",
            delta=f"{len(hm_agg)} / {total_possible_cells} creator–platform pairs active"
        )

    st.markdown("#### Platform Footprint Breakdown")
    grouped_df = acc_summary_df.copy()
    grouped_df['followers_str'] = grouped_df['latest_followers'].apply(lambda x: f"{int(x):,d}")
    grouped_df['growth_str'] = grouped_df.apply(
        lambda r: f"{int(r['net_growth']):+,d} ({float(r['growth_pct']):+.1f}%)", axis=1
    )
    fig_grouped = px.bar(
        grouped_df,
        x='creator',
        y='latest_followers',
        color='platform',
        barmode='group',
        color_discrete_map=PLATFORM_COLORS,
        custom_data=['creator', 'platform', 'username', 'latest_date', 'followers_str', 'growth_str'],
        title="Channel Comparison across Creators"
    )
    fig_grouped.update_traces(
        hovertemplate=(
            "<b>%{customdata[0]} · %{customdata[1]}</b> (@%{customdata[2]})<br>"
            "Latest Date: %{customdata[3]}<br>"
            "Followers: <b>%{customdata[4]}</b><br>"
            "Period Growth: %{customdata[5]}"
            "<extra></extra>"
        )
    )
    apply_chart_theme(fig_grouped)
    fig_grouped.update_layout(yaxis_title="Followers", xaxis_title="Creator")
    st.plotly_chart(fig_grouped, use_container_width=True)

    st.divider()
    # Benchmark Leaderboard Table
    st.markdown("#### 📋 Benchmarking Scorecard & Growth Index")
    bench_table = creator_summary.copy()
    bench_table['Current Followers'] = bench_table['total_followers'].apply(lambda x: f"{int(x):,d}")
    bench_table['Net Gain'] = bench_table['net_growth'].apply(lambda x: f"{int(x):+,d}")
    bench_table['Growth Rate'] = bench_table['growth_rate'].apply(lambda x: f"{x:+.1f}%")
    bench_table['Velocity'] = bench_table['daily_velocity'].apply(lambda x: f"{x:+.1f}/day")
    bench_table = bench_table[['creator', 'Current Followers', 'Net Gain', 'Growth Rate', 'Velocity', 'accounts_count']]
    bench_table.columns = ['Creator', 'Total Followers', 'Net Gain', 'Growth %', 'Daily Velocity', 'Active Accounts']
    st.dataframe(bench_table, hide_index=True, use_container_width=True)

    # Growth Index: normalize each creator's window start to 100 for fair comparison
    st.markdown("#### Growth Index (Window Start = 100)")
    index_df = creator_summary[['creator', 'start_followers', 'total_followers', 'net_growth', 'growth_rate', 'platforms_str']].copy()
    index_df['growth_index'] = (
        index_df['total_followers'] / index_df['start_followers'].replace(0, np.nan) * 100
    ).round(1)
    index_df['index_str'] = index_df['growth_index'].apply(lambda x: f"{x:.1f}" if pd.notna(x) else "N/A")
    index_df['start_str'] = index_df['start_followers'].apply(lambda x: f"{int(x):,d}")
    index_df['latest_str'] = index_df['total_followers'].apply(lambda x: f"{int(x):,d}")
    index_df['growth_str'] = index_df.apply(
        lambda r: f"{int(r['net_growth']):+,d} ({float(r['growth_rate']):+.1f}%)", axis=1
    )

    if index_df['growth_index'].dropna().empty:
        st.info(
            "📐 **Growth Index unavailable** — selected creators started at 0 followers in this window. "
            "Widen the Date Window or record an earlier non-zero snapshot in **➕ Add Data**."
        )
    else:
        fig_index = px.bar(
            index_df,
            x='creator',
            y='growth_index',
            color='creator',
            text='growth_index',
            custom_data=['creator', 'platforms_str', 'index_str', 'start_str', 'latest_str', 'growth_str'],
            title="Growth Index by Creator — 100 Means No Change"
        )
        fig_index.update_traces(
            hovertemplate=(
                "<b>%{customdata[0]}</b><br>"
                "Platforms: %{customdata[1]}<br>"
                f"Window: {window_label}<br>"
                "Growth Index: <b>%{customdata[2]}</b><br>"
                "Start → Latest: %{customdata[3]} → %{customdata[4]}<br>"
                "Period Growth: %{customdata[5]}"
                "<extra></extra>"
            )
        )
        fig_index.add_hline(
            y=100,
            line_dash="dash",
            line_color="#94A3B8",
            annotation_text="Baseline (100)"
        )
        apply_chart_theme(fig_index)
        fig_index.update_layout(yaxis_title="Growth Index", xaxis_title="Creator")
        st.plotly_chart(fig_index, use_container_width=True)

    st.divider()
    st.markdown("### 🏅 Account Leaderboards")
    # Highest-followers ranking: every account ordered by latest follower count
    st.markdown("#### 🏆 Highest-Followers Leaderboard")
    rank_df = acc_summary_df[['creator', 'platform', 'latest_followers']].sort_values(
        'latest_followers', ascending=False
    ).reset_index(drop=True)
    rank_df['rank'] = rank_df.index + 1

    # Done-when check: rank #1 must equal the highest count in the data
    ranking_ok = rank_df.loc[0, 'latest_followers'] == acc_summary_df['latest_followers'].max()

    rank_df['Rank'] = rank_df['rank'].apply(format_rank_badge)
    rank_df['Latest Followers'] = rank_df['latest_followers'].apply(lambda x: f"{int(x):,d}")
    rank_df = rank_df[['Rank', 'creator', 'platform', 'Latest Followers']]
    rank_df.columns = ['Rank', 'Creator', 'Platform', 'Latest Followers']
    st.dataframe(rank_df, hide_index=True, use_container_width=True)

    if ranking_ok:
        st.caption("✅ Verified: the 🥇 row matches the highest follower count in the filtered data.")
    else:
        st.error("❌ Ranking mismatch — rank #1 does not match the highest count in the data.")

    # Largest-gain ranking: rank by ABSOLUTE gain (latest - start), not by size
    st.markdown("#### 📈 Largest-Gain Leaderboard (Absolute Gain)")
    gain_df = acc_summary_df[['creator', 'platform', 'latest_followers', 'net_growth']].sort_values(
        'net_growth', ascending=False
    ).reset_index(drop=True)
    gain_df['rank'] = gain_df.index + 1

    # Done-when checks: (1) #1 has the biggest gain, (2) order differs from follower-count order
    gain_ok = gain_df.loc[0, 'net_growth'] == acc_summary_df['net_growth'].max()
    follower_order = list(zip(
        acc_summary_df.sort_values('latest_followers', ascending=False)['creator'],
        acc_summary_df.sort_values('latest_followers', ascending=False)['platform']
    ))
    gain_order = list(zip(gain_df['creator'], gain_df['platform']))
    orders_differ = follower_order != gain_order

    gain_df['Rank'] = gain_df['rank'].apply(format_rank_badge)
    gain_df['Net Gain'] = gain_df['net_growth'].apply(lambda x: f"{int(x):+,d}")
    gain_df['Total Followers'] = gain_df['latest_followers'].apply(lambda x: f"{int(x):,d}")
    gain_df = gain_df[['Rank', 'creator', 'platform', 'Net Gain', 'Total Followers']]
    gain_df.columns = ['Rank', 'Creator', 'Platform', 'Net Gain', 'Total Followers']
    st.dataframe(gain_df, hide_index=True, use_container_width=True)

    if gain_ok and orders_differ:
        st.caption("✅ Verified: #1 has the largest gain, and this order differs from the Total-Followers ranking — being biggest ≠ growing fastest.")
    elif gain_ok:
        st.warning("⚠️ Sorted correctly, but this filter makes both rankings identical — change the date range or creator filter to see them diverge.")
    else:
        st.error("❌ Gain ranking mismatch — rank #1 does not have the largest net gain.")

    # Highest-growth-% ranking: rank by RELATIVE growth ((latest - start) / start * 100)
    st.markdown("#### 🚀 Highest-Growth-% Leaderboard (Relative Growth)")
    pct_df = acc_summary_df[
        ['creator', 'platform', 'start_followers', 'latest_followers', 'net_growth', 'growth_pct']
    ].sort_values('growth_pct', ascending=False).reset_index(drop=True)
    pct_df['rank'] = pct_df.index + 1

    # Done-when checks: (1) #1 has the highest growth %, (2) order differs from absolute-gain order
    pct_ok = pct_df.loc[0, 'growth_pct'] == acc_summary_df['growth_pct'].max()
    pct_order = list(zip(pct_df['creator'], pct_df['platform']))
    pct_differs_from_gain = pct_order != gain_order

    pct_df['Rank'] = pct_df['rank'].apply(format_rank_badge)
    pct_df['Growth %'] = pct_df['growth_pct'].apply(lambda x: f"{x:+.1f}%")
    pct_df['Net Gain'] = pct_df['net_growth'].apply(lambda x: f"{int(x):+,d}")
    pct_df['Total Followers'] = pct_df['latest_followers'].apply(lambda x: f"{int(x):,d}")
    zero_baseline_count = int((pct_df['start_followers'] == 0).sum())
    pct_df = pct_df[['Rank', 'creator', 'platform', 'Growth %', 'Net Gain', 'Total Followers']]
    pct_df.columns = ['Rank', 'Creator', 'Platform', 'Growth %', 'Net Gain', 'Total Followers']
    st.dataframe(pct_df, hide_index=True, use_container_width=True)

    if pct_ok and pct_differs_from_gain:
        st.caption("✅ Verified: #1 has the highest growth %, and this order differs from the Largest-Gain ranking — fastest relative growth ≠ largest absolute gain.")
    elif pct_ok:
        st.warning("⚠️ Sorted correctly, but this filter makes the Growth-% and Absolute-Gain rankings identical — change the date range or creator filter to see them diverge.")
    else:
        st.error("❌ Growth-% ranking mismatch — rank #1 does not have the highest relative growth.")

    if zero_baseline_count > 0:
        st.caption(f"ℹ️ Note: {zero_baseline_count} account(s) started at 0 followers in this window and are shown as +0.0% relative growth.")


# =========================================================
# =========================================================
# TAB 5: RAW DATA & SINGLE-ACCOUNT DEEP-DIVE
# =========================================================
with tab_raw:
    st.markdown("### 🗂️ Raw Filtered Data")
    st.caption(
        f"Showing only rows matching your active sidebar filters: "
        f"**{len(export_df):,}** rows · **{len(selected_creators)}** creator(s) · "
        f"**{len(selected_platforms)}** platform(s) · {start_date} → {end_date}"
    )

    raw_search = st.text_input(
        "Filter rows by keyword (creator, platform, username, or date)",
        value="",
        placeholder="e.g., Alice, YouTube, 2023-10",
        key="raw_data_search"
    ).strip().lower()

    if raw_search:
        raw_mask = export_df.astype(str).apply(
            lambda col: col.str.lower().str.contains(raw_search, na=False, regex=False)
        ).any(axis=1)
        raw_view_df = export_df[raw_mask].reset_index(drop=True)
    else:
        raw_view_df = export_df

    dl_c1, dl_c2 = st.columns(2)
    with dl_c1:
        st.download_button(
            label=f"📥 Download Filtered CSV ({len(export_df):,} rows)",
            data=filtered_csv_bytes,
            file_name=export_filename,
            mime="text/csv",
            use_container_width=True,
            key="raw_tab_download_filtered_csv"
        )
    with dl_c2:
        st.download_button(
            label=f"📊 Download Account Summary CSV ({len(acc_summary_df)} accounts)",
            data=summary_csv_bytes,
            file_name=summary_export_filename,
            mime="text/csv",
            use_container_width=True,
            key="raw_tab_download_summary_csv"
        )

    if raw_view_df.empty:
        if raw_search:
            st.info(
                f"🔍 **No rows contain “{raw_search}”.** Clear the search box above to see all "
                f"{len(export_df):,} filtered rows, or try a shorter keyword (part of a creator name, "
                "platform, username, or YYYY-MM)."
            )
        else:
            st.info(
                "📭 **No rows match the sidebar filters.** Widen the date window or re-select "
                "creators/platforms in the sidebar — see the banner at the top of the dashboard."
            )
    else:
        st.dataframe(raw_view_df, hide_index=True, use_container_width=True)
        if raw_search:
            st.caption(f"Search matched **{len(raw_view_df):,}** of **{len(export_df):,}** filtered rows.")

    st.markdown("---")
    st.markdown("### 🔍 Single Account Deep-Dive")
    
    account_choices = [f"{row['creator']} • {row['platform']} (@{row['username']})" for _, row in acc_summary_df.iterrows()]
    
    selected_acc_label = st.selectbox("Select Social Account to Analyze", account_choices)
    
    if selected_acc_label:
        selected_row = acc_summary_df.iloc[account_choices.index(selected_acc_label)]
        
        # Single account subset from filtered_df
        single_df = filtered_df[
            (filtered_df['creator'] == selected_row['creator']) &
            (filtered_df['platform'] == selected_row['platform']) &
            (filtered_df['username'] == selected_row['username'])
        ].sort_values('date')

        # Single Account KPI Cards (show 30-Day Growth card ONLY when enough history exists)
        has_single_30d = pd.notna(selected_row['growth_30d'])
        akpi_cols = st.columns(6 if has_single_30d else 5)
        with akpi_cols[0]:
            st.metric(
                label="Latest Followers",
                value=f"{int(selected_row['latest_followers']):,d}",
                delta=f"{int(selected_row['net_growth']):+,d} ({selected_row['growth_pct']:+.1f}%)"
            )
        with akpi_cols[1]:
            if pd.notna(selected_row['growth_7d']):
                gap_s = int(selected_row['days_gap_7d'])
                match_s = "exact 7d" if gap_s == 7 else f"closest {gap_s}d"
                st.metric(
                    label="7-Day Growth",
                    value=f"{int(selected_row['growth_7d']):+,d}",
                    delta=f"{float(selected_row['growth_7d_pct']):+.1f}% vs {selected_row['ref_date_7d']} ({match_s})"
                )
            else:
                st.metric(label="7-Day Growth", value="N/A", delta="Need ≥2 dates")
        col_offset = 2
        if has_single_30d:
            with akpi_cols[2]:
                gap_30 = int(selected_row['days_gap_30d'])
                match_30 = "exact 30d" if gap_30 == 30 else f"closest {gap_30}d"
                st.metric(
                    label="30-Day Growth",
                    value=f"{int(selected_row['growth_30d']):+,d}",
                    delta=f"{float(selected_row['growth_30d_pct']):+.1f}% vs {selected_row['ref_date_30d']} ({match_30})"
                )
            col_offset = 3
        with akpi_cols[col_offset]:
            st.metric(
                label="Historical Peak",
                value=f"{int(selected_row['peak_followers']):,d}",
                delta="All-time high"
            )
        with akpi_cols[col_offset + 1]:
            ff = selected_row['ff_ratio']
            st.metric(
                label="F/F Ratio",
                value=f"{ff:.1f}x" if ff is not None and not pd.isna(ff) else "N/A",
                delta=f"Following: {selected_row['latest_following']}"
            )
        with akpi_cols[col_offset + 2]:
            fpp = selected_row['followers_per_post']
            st.metric(
                label="Followers / Post",
                value=f"{int(fpp):,d}" if fpp is not None and not pd.isna(fpp) else "N/A",
                delta=f"Total Posts: {selected_row['latest_posts']}"
            )

        # Single Account Growth Chart with exact follower, date, and change hover details
        single_plot_df = single_df.copy()
        single_plot_df['date_str'] = single_plot_df['date'].dt.strftime('%b %d, %Y')
        single_plot_df['prev_f'] = single_plot_df['followers'].shift(1)
        single_plot_df['followers_str'] = single_plot_df['followers'].apply(lambda x: f"{int(x):,d}")
        single_plot_df['change_str'] = single_plot_df.apply(
            lambda r: format_change_str(r['followers'], r['prev_f']),
            axis=1
        )
        single_plot_df['following_str'] = single_plot_df['following'].apply(lambda x: f"{int(x):,d}")
        single_plot_df['posts_str'] = single_plot_df['posts'].apply(lambda x: f"{int(x):,d}")

        if len(single_plot_df) < 2:
            st.info(
                "📈 **Not enough snapshots to plot a trajectory** — this account has only 1 snapshot in the active window. "
                "Widen the Date Window in the sidebar or log another snapshot in **➕ Add Data**."
            )
        else:
            fig_single = px.area(
                single_plot_df,
                x='date',
                y='followers',
                custom_data=['creator', 'platform', 'username', 'date_str', 'followers_str', 'change_str', 'following_str', 'posts_str'],
                title=f"Follower Trajectory: {selected_row['creator']} on {selected_row['platform']} (@{selected_row['username']})",
                color_discrete_sequence=[get_platform_color(selected_row['platform'])]
            )
            fig_single.update_traces(
                hovertemplate=(
                    "<b>%{customdata[0]} · %{customdata[1]}</b> (@%{customdata[2]})<br>"
                    "Date: %{customdata[3]}<br>"
                    "Followers: <b>%{customdata[4]}</b><br>"
                    "Change: %{customdata[5]}<br>"
                    "Following: %{customdata[6]} · Posts: %{customdata[7]}"
                    "<extra></extra>"
                )
            )
            apply_chart_theme(fig_single)
            st.plotly_chart(fig_single, use_container_width=True)

        # Granular Historical Snapshots Log
        st.markdown("#### Historical Records Log")
        display_single = single_df[['date', 'followers', 'following', 'posts']].copy()
        display_single['date'] = display_single['date'].apply(fmt_date)
        display_single['daily_change'] = display_single['followers'].diff().fillna(0).apply(fmt_delta)
        display_single['followers'] = display_single['followers'].apply(fmt_count)
        display_single['following'] = display_single['following'].apply(fmt_count)
        display_single['posts'] = display_single['posts'].apply(fmt_count)
        display_single.columns = ['Date', 'Followers', 'Following', 'Posts Count', 'Daily Change']
        st.dataframe(display_single, hide_index=True, use_container_width=True)


# =========================================================
# TAB 4: ADD DATA & MANAGEMENT
# =========================================================
with tab_studio:
    st.markdown("### ➕ Add Data & Manage Database")
    st.markdown("Add creators, connect social accounts, log follower snapshots, or import datasets via CSV.")

    st_col1, st_col2 = st.columns([1, 1])

    with st_col1:
        st.markdown("#### 📁 CSV Import & Export")
        uploaded_file = st.file_uploader("Upload CSV File", type=["csv"], help="Expected columns: creator, platform, username, date, followers, [optional: following, posts]")
        
        if uploaded_file is not None:
            file_name = getattr(uploaded_file, "name", "the uploaded file")
            import_preview = None
            try:
                with st.spinner(f"Reading and validating {file_name}..."):
                    import_preview = pd.read_csv(uploaded_file)
            except pd.errors.EmptyDataError:
                st.error(
                    f"📄 **{file_name} is empty.** Add a header row plus at least one data row, "
                    "save it as CSV, and upload it again."
                )
            except UnicodeDecodeError:
                st.error(
                    f"🔤 **{file_name} could not be read as UTF-8 text.** Re-save it from Excel or "
                    "Google Sheets as a CSV (UTF-8) and upload it again."
                )
            except pd.errors.ParserError:
                st.error(
                    f"🧩 **{file_name} could not be parsed as CSV.** Check for unclosed quotation marks "
                    "or extra commas inside unquoted cells, re-export it as CSV, and upload it again."
                )
            except Exception as e:
                st.error(friendly_error(e, f"Reading {file_name}"))

            if import_preview is not None and import_preview.empty:
                st.error(
                    f"📄 **{file_name} has a header but no data rows.** Add at least one snapshot row "
                    "below the header and upload it again."
                )
                import_preview = None

            if import_preview is not None:
                st.markdown("**Preview Uploaded File:**")
                st.dataframe(import_preview.head(3), use_container_width=True)

                required_cols = ['creator', 'platform', 'username', 'date', 'followers']
                missing_cols = [c for c in required_cols if c not in import_preview.columns]
                if missing_cols:
                    st.error(
                        f"❌ **Missing required column(s): {', '.join(missing_cols)}.** "
                        f"Found in your file: {', '.join(str(c) for c in import_preview.columns)}."
                    )
                    st.code(
                        "creator,platform,username,date,followers,following,posts\n"
                        "Alice,Instagram,alice_instagram,2023-10-31,48250,610,320",
                        language="csv",
                    )
                    st.caption(
                        "Copy this header row into your file (keep `creator, platform, username, date, "
                        "followers` at minimum), then upload it again."
                    )
                else:
                    # Validate rows up front so mistakes get an explanation instead of vanishing silently
                    def _is_blank(col):
                        values = import_preview[col]
                        stripped = values.astype(str).str.strip()
                        return values.isna() | stripped.eq("") | stripped.str.lower().eq("nan")

                    blank_mask = (
                        _is_blank("creator") | _is_blank("platform")
                        | _is_blank("username") | _is_blank("date")
                    )
                    # Same parsing the dashboard applies after loading, so results match what will be shown
                    raw_date_strs = import_preview["date"].astype(str).str.strip()
                    parsed_dates = pd.to_datetime(import_preview["date"], errors="coerce")
                    bad_date_mask = (~blank_mask) & parsed_dates.isna()
                    future_date_mask = (~blank_mask) & parsed_dates.notna() & (parsed_dates.dt.date > datetime.now().date())
                    non_iso_date_mask = (~blank_mask) & parsed_dates.notna() & (~raw_date_strs.str.match(r"^\d{4}-\d{2}-\d{2}$"))

                    MAX_IMPORT_COUNT = 1_000_000_000_000
                    def _bad_count_mask(col_name):
                        vals = pd.to_numeric(
                            import_preview[col_name].astype(str).str.replace(",", "", regex=False).str.strip(),
                            errors="coerce",
                        )
                        return vals, (vals.isna() | (~np.isfinite(vals)) | (vals < 0) | (vals > MAX_IMPORT_COUNT))

                    followers_num, bad_followers_mask = _bad_count_mask("followers")
                    opt_bad_notes = []
                    for opt_col in ("following", "posts"):
                        if opt_col in import_preview.columns:
                            opt_nonblank = ~_is_blank(opt_col)
                            _, opt_bad = _bad_count_mask(opt_col)
                            opt_bad_count = int((opt_nonblank & opt_bad).sum())
                            if opt_bad_count:
                                opt_bad_notes.append(f"{opt_bad_count} invalid `{opt_col}` value(s) will default to 0")

                    blank_user_mask = (
                        import_preview["username"].astype(str).str.strip().str.lstrip("@").str.strip().eq("")
                    )
                    blank_mask = blank_mask | blank_user_mask

                    valid_mask = ~(blank_mask | bad_date_mask | future_date_mask | bad_followers_mask)
                    skipped = int((~valid_mask).sum())

                    # Detect duplicate (creator, platform, username, date) rows inside the uploaded file
                    dup_count = 0
                    if valid_mask.any():
                        _valid_keys = pd.DataFrame({
                            "c": import_preview.loc[valid_mask, "creator"].astype(str).str.strip().str.lower(),
                            "p": import_preview.loc[valid_mask, "platform"].astype(str).str.strip().str.lower(),
                            "u": import_preview.loc[valid_mask, "username"].astype(str).str.strip().str.lstrip("@").str.strip().str.lower(),
                            "d": parsed_dates.loc[valid_mask].dt.strftime("%Y-%m-%d"),
                        })
                        dup_count = int(_valid_keys.duplicated(keep="last").sum())

                    if skipped:
                        reasons = []
                        if blank_mask.any():
                            reasons.append(f"{int(blank_mask.sum())} row(s) missing creator/platform/username/date")
                        if bad_date_mask.any():
                            reasons.append(
                                f"{int(bad_date_mask.sum())} row(s) with unreadable dates "
                                "(use YYYY-MM-DD, e.g. 2023-10-31)"
                            )
                        if future_date_mask.any():
                            reasons.append(f"{int(future_date_mask.sum())} row(s) with future dates")
                        if bad_followers_mask.any():
                            reasons.append(
                                f"{int(bad_followers_mask.sum())} row(s) with invalid, negative, infinite, "
                                f"or oversized (> {MAX_IMPORT_COUNT:,}) follower counts"
                            )
                        st.warning(
                            f"⚠️ **{skipped:,} of {len(import_preview):,} row(s) will be skipped:** "
                            + "; ".join(reasons) + "."
                        )
                        st.dataframe(import_preview.loc[~valid_mask].head(3), use_container_width=True)

                    if opt_bad_notes:
                        st.info("ℹ️ Optional column cleanup: " + "; ".join(opt_bad_notes) + ".")

                    if non_iso_date_mask.any():
                        st.info(
                            f"🗓️ **{int(non_iso_date_mask.sum())} row(s)** use non-ISO date formatting — "
                            "they will be converted to `YYYY-MM-DD`. Use ISO dates to avoid DD/MM vs MM/DD ambiguity."
                        )

                    if dup_count > 0:
                        st.info(
                            f"🔁 **{dup_count:,} duplicate row(s)** share the same account and date inside this file — "
                            "the last occurrence in the file will be kept."
                        )

                    if not valid_mask.any():
                        st.error("❌ **No rows are importable.** Correct the problems listed above and upload the file again.")
                    elif st.button("🚀 Confirm & Import Records into Database", type="primary"):
                        to_import = import_preview.loc[valid_mask].copy()
                        to_import["date"] = parsed_dates.loc[valid_mask].dt.strftime("%Y-%m-%d")
                        to_import["followers"] = followers_num.loc[valid_mask].round().astype("int64")
                        try:
                            with st.spinner(f"Importing {len(to_import):,} records into SQLite database..."):
                                count = import_csv_data(to_import)
                        except Exception as e:
                            st.error(friendly_error(e, "Importing the CSV"))
                            st.info("Nothing was saved — fix the reported problem and press Import again.")
                        else:
                            notes = []
                            if skipped:
                                notes.append(f"{skipped:,} skipped")
                            if dup_count:
                                notes.append(f"{dup_count:,} duplicate(s) merged")
                            extra_note = f" ({', '.join(notes)})" if notes else ""
                            flash(f"✅ Processed {count:,} of {len(to_import):,} valid CSV records{extra_note}.")
                            st.rerun()

        # Quick Seed Button
        st.markdown("---")
        st.markdown("#### ⚡ Quick Seed Sample Data")
        if st.button("Load Expanded Demo Dataset (Alice, Bob, Charlie, Diana, Evan, Fiona • 6 Platforms)"):
            try:
                with st.spinner("Loading sample dataset into local database..."):
                    c = seed_sample_data(clear_first=True)
            except Exception as e:
                st.error(friendly_error(e, "Loading the demo dataset"))
                st.info("Fix the reported problem and press the button again, or upload your own CSV above.")
            else:
                if c > 0:
                    flash(f"⚡ Loaded {c:,} records from data/sample_data.csv into the dashboard.")
                    st.rerun()
                else:
                    st.warning(
                        "No records were loaded: `data/sample_data.csv` is missing or has no data rows. "
                        "Upload a CSV above or use the generator below."
                    )

        # Synthetic Data Generator Studio
        st.markdown("---")
        st.markdown("#### 🎲 Synthetic Data Generator Studio")
        st.caption("Generate custom synthetic creator datasets with custom parameters, viral surge rates, and date ranges on the fly.")
        
        with st.expander("🛠️ Open Synthetic Data Generator Controls", expanded=False):
            with st.form("synthetic_generator_form"):
                gen_creators = st.multiselect(
                    "Select Creators to Simulate",
                    options=["Alice", "Bob", "Charlie", "Diana", "Evan", "Fiona", "George", "Hannah"],
                    default=["Alice", "Bob", "Charlie", "Diana", "Evan", "Fiona"]
                )
                gen_platforms = st.multiselect(
                    "Select Social Platforms",
                    options=["Instagram", "Twitter", "TikTok", "YouTube", "LinkedIn", "Threads", "Facebook", "Pinterest"],
                    default=["Instagram", "Twitter", "TikTok", "YouTube", "LinkedIn", "Threads"]
                )
                
                col_g1, col_g2 = st.columns(2)
                with col_g1:
                    gen_start_date = st.date_input("Simulation Start Date", value=datetime(2023, 8, 1).date())
                    gen_days = st.slider("Days to Simulate", min_value=14, max_value=180, value=92, step=7)
                with col_g2:
                    gen_surge_prob = st.slider("Viral Surge Chance (%)", min_value=0.5, max_value=10.0, value=3.5, step=0.5)
                    gen_seed = st.number_input("Random Seed (Reproducibility)", value=42, step=1)
                
                col_opt1, col_opt2 = st.columns(2)
                with col_opt1:
                    gen_clear_db = st.checkbox("Clear existing database records", value=True)
                with col_opt2:
                    gen_update_sample_csv = st.checkbox("Update data/sample_data.csv", value=True)

                submit_gen = st.form_submit_button("🚀 Generate & Seed into Dashboard", type="primary")

                if submit_gen:
                    if not gen_creators or not gen_platforms:
                        st.error(
                            "🎯 **Pick at least one creator and one platform.** Use the two lists above to "
                            "choose who to simulate, then press Generate & Seed again."
                        )
                    else:
                        from generate_data import generate_dataset, save_to_csv
                        gen_label = (
                            f"Generating {len(gen_creators)} creators × {len(gen_platforms)} platforms "
                            f"over {gen_days} days…"
                        )
                        try:
                            with st.status(gen_label, expanded=True) as gen_status:
                                gen_df = generate_dataset(
                                    creators=gen_creators,
                                    platforms=gen_platforms,
                                    start_date=str(gen_start_date),
                                    days=gen_days,
                                    surge_prob=gen_surge_prob / 100.0,
                                    seed=int(gen_seed)
                                )
                                if gen_update_sample_csv:
                                    gen_status.update(label="✍️ Writing data/sample_data.csv…", state="running")
                                    sample_file = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "sample_data.csv")
                                    save_to_csv(gen_df, sample_file)

                                gen_status.update(label="🗄️ Seeding snapshots into SQLite…", state="running")
                                if gen_clear_db:
                                    clear_all_data()
                                imported_count = import_csv_data(gen_df)
                                gen_status.update(
                                    label=f"✅ Done — {imported_count:,} snapshots loaded",
                                    state="complete"
                                )
                        except Exception as e:
                            st.error(friendly_error(e, "Generating the synthetic dataset"))
                            st.info(
                                "Fix the reported problem and press **Generate & Seed** again. "
                                "If “Clear existing database records” was ticked, running it again "
                                "will reload the dashboard with a fresh dataset."
                            )
                        else:
                            flash(
                                f"✅ Generated and loaded {imported_count:,} snapshots across "
                                f"{len(gen_creators)} creators & {len(gen_platforms)} channels!"
                            )
                            st.rerun()

        # Export active filtered view
        st.markdown("---")
        st.markdown("#### 💾 Export Current View")
        st.caption(
            f"Matches active filters: **{len(export_df):,}** rows · "
            f"**{len(selected_creators)}** creator(s) · **{len(selected_platforms)}** platform(s) · "
            f"{start_date} → {end_date}"
        )
        st.download_button(
            label=f"📥 Download Filtered Data as CSV ({len(export_df):,} rows)",
            data=filtered_csv_bytes,
            file_name=export_filename,
            mime="text/csv",
            use_container_width=True,
            key="studio_download_filtered_csv"
        )
        st.download_button(
            label=f"📊 Download Account Summary CSV ({len(acc_summary_df)} accounts)",
            data=summary_csv_bytes,
            file_name=summary_export_filename,
            mime="text/csv",
            use_container_width=True,
            key="studio_download_summary_csv"
        )
        with st.expander("Preview filtered export (first 10 rows)", expanded=False):
            st.dataframe(export_df.head(10), hide_index=True, use_container_width=True)

    with st_col2:
        st.markdown("#### ✍️ Manual Data Entry")
        
        # 1. Add Creator
        with st.expander("➕ Add New Creator", expanded=False):
            with st.form("manual_add_creator", clear_on_submit=True):
                new_c_name = st.text_input("Creator Name", placeholder="e.g., Sarah Jenkins")
                if st.form_submit_button("Save Creator"):
                    if new_c_name.strip():
                        try:
                            with st.spinner(f"Saving creator '{new_c_name.strip()}' to the local database..."):
                                created = add_creator(new_c_name)
                        except Exception as e:
                            st.error(friendly_error(e, "Saving the creator"))
                            st.info("Fix the reported problem and press Save Creator again.")
                        else:
                            if created:
                                flash(
                                    f"✅ Creator '{new_c_name.strip()}' added. Next: connect a social "
                                    "account below, then record a snapshot — the creator appears in "
                                    "charts once it has data."
                                )
                                st.rerun()
                            else:
                                st.warning(
                                    f"**{new_c_name.strip()}** already exists — pick a different name, "
                                    "or connect a social account to the existing creator below."
                                )
                    else:
                        st.error("✏️ **Creator name cannot be empty.** Type a name (for example `Sarah Jenkins`) and press Save Creator.")

        # 2. Add Social Account
        try:
            all_db_creators = get_all_creators()
        except Exception as e:
            st.error(friendly_error(e, "Loading creators"))
            all_db_creators = []
        with st.expander("➕ Connect Social Account", expanded=False):
            if all_db_creators:
                with st.form("manual_add_account", clear_on_submit=True):
                    chosen_c = st.selectbox("Select Creator", all_db_creators)
                    new_plat = st.selectbox("Platform", ["Instagram", "Twitter", "YouTube", "TikTok", "LinkedIn", "Other"])
                    new_user = st.text_input("Handle / Username (without @)", placeholder="e.g., sarah_official")
                    if st.form_submit_button("Save Account"):
                        clean_user = (new_user or "").strip().lstrip("@").strip()
                        if clean_user:
                            try:
                                with st.spinner(f"Connecting @{clean_user} on {new_plat}..."):
                                    res = add_account(chosen_c, new_plat, clean_user)
                            except Exception as e:
                                st.error(friendly_error(e, "Saving the account"))
                                st.info("Fix the reported problem and press Save Account again.")
                            else:
                                if res == "duplicate":
                                    st.warning(
                                        f"**@{clean_user}** is already connected to {chosen_c} on {new_plat} "
                                        "— use a different handle or platform."
                                    )
                                elif res:
                                    flash(
                                        f"✅ Account connected: {chosen_c} • {new_plat} (@{clean_user}). "
                                        "Next: record a snapshot below so it shows up in the dashboard."
                                    )
                                    st.rerun()
                                else:
                                    st.error(
                                        f"❌ Could not connect the account: **{chosen_c}** was not found in the "
                                        "database. Refresh the page (it may have been removed) and try again."
                                    )
                        else:
                            st.error("✏️ **Username cannot be empty.** Type a handle without the @ (for example `sarah_official`).")
            else:
                st.info("Add a creator first — use **Add New Creator** above, then come back here.")

        # 3. Record Snapshot
        try:
            all_db_accounts = get_all_accounts()
        except Exception as e:
            st.error(friendly_error(e, "Loading accounts"))
            all_db_accounts = []
        with st.expander("➕ Log Follower Snapshot", expanded=True):
            if all_db_accounts:
                acc_labels = [f"{a[1]} • {a[2]} (@{a[3]})" for a in all_db_accounts]
                with st.form("manual_add_snapshot", clear_on_submit=True):
                    chosen_acc_idx = st.selectbox("Select Account", range(len(acc_labels)), format_func=lambda i: acc_labels[i])
                    snap_date = st.date_input("Date", value=datetime.now().date())
                    snap_followers = st.number_input("Followers Count", min_value=0, max_value=1_000_000_000_000, step=100)
                    snap_following = st.number_input("Following Count (Optional)", min_value=0, max_value=1_000_000_000_000, step=10, value=0)
                    snap_posts = st.number_input("Total Posts (Optional)", min_value=0, max_value=1_000_000_000_000, step=1, value=0)
                    
                    if st.form_submit_button("Save Snapshot"):
                        if snap_date > datetime.now().date():
                            st.error(
                                f"🗓️ **{fmt_date(snap_date)} is in the future.** Snapshots must be today or an "
                                "earlier date — pick a past date and press Save Snapshot again."
                            )
                        else:
                            target_acc_id = all_db_accounts[chosen_acc_idx][0]
                            try:
                                with st.spinner(f"Recording snapshot for {acc_labels[chosen_acc_idx]}..."):
                                    saved = add_snapshot(target_acc_id, str(snap_date), snap_followers, snap_following, snap_posts)
                            except Exception as e:
                                st.error(friendly_error(e, "Saving the snapshot"))
                                st.info("Fix the reported problem and press Save Snapshot again.")
                            else:
                                if saved:
                                    flash(
                                        f"✅ Snapshot saved for {acc_labels[chosen_acc_idx]} — "
                                        f"{fmt_count(snap_followers)} followers on {fmt_date(snap_date)}."
                                    )
                                    st.rerun()
                                else:
                                    st.error(
                                        "❌ The snapshot could not be saved. Refresh the page and try again — "
                                        "if it keeps failing, the database may need a reset below."
                                    )
            else:
                st.info("Add an account first before recording snapshots.")

        # 4. Danger Zone: Reset Database
        with st.expander("⚠️ Database Maintenance & Reset"):
            st.warning("Clear all database records to start fresh.")
            if st.button("🚨 Reset / Clear All Database Records"):
                try:
                    with st.spinner("Clearing all database records..."):
                        clear_all_data()
                except Exception as e:
                    st.error(friendly_error(e, "Clearing the database"))
                    st.info("No records were deleted. Fix the reported problem and press Reset again.")
                else:
                    flash("🗑️ All database records cleared. The dashboard is now empty — seed demo data below.")
                    st.rerun()


# =========================================================
# TAB 6: ABOUT & METHODOLOGY
# =========================================================
with tab_about:
    st.markdown("### ℹ️ About FollowerScope")
    st.markdown(
        "**FollowerScope** helps creators and social media teams track follower growth across multiple platforms in one place, "
        "making it easy to spot which channels are accelerating, compare creators fairly, and catch momentum shifts without wrestling with spreadsheets."
    )

    st.markdown("#### 🧭 Where to Click (Tab Guide)")
    nav_guide_df = pd.DataFrame([
        {"Tab": "📊 Overview", "Best For": "Big-picture audience footprint, platform share donut, cumulative expansion, and platform scorecard."},
        {"Tab": "📈 Growth", "Best For": "Day-over-day change, 7-day rolling trend, milestone forecast, top surge days, and 7d / 30d account tables."},
        {"Tab": "⚔️ Compare Creators", "Best For": "Head-to-head creator bars, Creator × Platform heatmap, Growth Index, and 3 separate leaderboards."},
        {"Tab": "➕ Add Data", "Best For": "Importing CSV files, seeding/generating demo data, adding creators/accounts/snapshots, or resetting the DB."},
        {"Tab": "🗂️ Raw Data", "Best For": "Searching every filtered row, downloading CSV exports, and inspecting one account in detail."},
        {"Tab": "ℹ️ About", "Best For": "Metric formulas, data-source honesty notice, and database summary."},
    ])
    st.dataframe(nav_guide_df, hide_index=True, use_container_width=True)

    st.markdown("#### 📐 How Metrics Are Calculated")
    metrics_guide_df = pd.DataFrame([
        {"Metric": "Net Growth", "Formula / Definition": "Latest Followers − Start Followers (within active date window)"},
        {"Metric": "Growth %", "Formula / Definition": "(Latest − Start) ÷ Start × 100 (0.0% if Start is 0)"},
        {"Metric": "Growth Index", "Formula / Definition": "Latest ÷ Start × 100 (100 means no change)"},
        {"Metric": "7-Day Growth", "Formula / Definition": "Latest vs closest prior snapshot to (Latest Date − 7 days); equidistant ties pick the earlier date"},
        {"Metric": "30-Day Growth", "Formula / Definition": "Latest vs closest prior snapshot 20–45 days earlier (hidden if no qualifying snapshot exists)"},
        {"Metric": "Daily Velocity", "Formula / Definition": "Net Growth ÷ max(1, days in window)"},
        {"Metric": "F/F Ratio", "Formula / Definition": "Latest Followers ÷ Latest Following (when Following > 0)"},
        {"Metric": "Followers / Post", "Formula / Definition": "Latest Followers ÷ Latest Posts (when Posts > 0)"},
        {"Metric": "Rule-Based Insights", "Formula / Definition": "Deterministic sentences generated directly from the computed tables above (no LLM used)"},
    ])
    st.dataframe(metrics_guide_df, hide_index=True, use_container_width=True)

    st.markdown("#### ⚠️ Data Source Status")
    if data_source_mode in ("sample", "mixed"):
        st.warning(data_source_banner)
    else:
        st.info(data_source_banner)

    st.markdown("#### 🗄️ Current Database Snapshot")
    ab_c1, ab_c2, ab_c3, ab_c4 = st.columns(4)
    with ab_c1:
        st.metric("Creators in DB", f"{raw_df['creator'].nunique()}")
    with ab_c2:
        st.metric("Accounts in DB", f"{raw_df.groupby(['creator', 'platform', 'username']).ngroups}")
    with ab_c3:
        st.metric("Total Snapshots", f"{len(raw_df):,d}")
    with ab_c4:
        st.metric("Full Date Span", f"{fmt_date(raw_df['date'].min())} → {fmt_date(raw_df['date'].max())}")

    st.caption(
        "Built with Python · Streamlit · Plotly · Pandas · NumPy · SQLite · "
        "Data stays 100% local in `followers_data.db`."
    )
