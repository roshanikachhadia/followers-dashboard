import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime, timedelta
import os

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
    clear_all_data
)

# ---------------------------------------------------------
# 1. PAGE CONFIGURATION & THEME STYLING
# ---------------------------------------------------------
st.set_page_config(
    page_title="CreatorPulse • Social Analytics Dashboard",
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Initialize database tables
create_tables()

# Platform Brand Color Palette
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
    }
    div[data-testid="stMetric"] [data-testid="stMetricValue"] {
        font-size: 1.85rem !important;
        font-weight: 700 !important;
        color: #F8FAFC !important;
    }

    /* Tab bar refinement */
    .stTabs [data-baseweb="tab-list"] {
        gap: 8px;
        background-color: rgba(15, 23, 42, 0.4);
        padding: 6px;
        border-radius: 12px;
        border: 1px solid rgba(255, 255, 255, 0.06);
    }
    .stTabs [data-baseweb="tab"] {
        border-radius: 8px;
        padding: 8px 16px;
        font-weight: 600;
        font-size: 0.9rem;
        color: #94A3B8;
        border: none !important;
    }
    .stTabs [aria-selected="true"] {
        background-color: #6366F1 !important;
        color: #FFFFFF !important;
        box-shadow: 0 2px 10px rgba(99, 102, 241, 0.4);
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
    }
    .badge-surge {
        background: rgba(16, 185, 129, 0.15);
        color: #6EE7B7;
        border: 1px solid rgba(16, 185, 129, 0.3);
    }
    
    /* Chart container */
    .plot-container {
        border-radius: 12px;
    }
</style>
""", unsafe_allow_html=True)


# ---------------------------------------------------------
# 2. HELPER FUNCTIONS
# ---------------------------------------------------------
def format_number(num):
    """Format large numbers with friendly suffixes (K, M)."""
    if pd.isna(num):
        return "0"
    num = float(num)
    sign = "-" if num < 0 else ""
    num = abs(num)
    if num >= 1_000_000:
        return f"{sign}{num / 1_000_000:.2f}M"
    elif num >= 1_000:
        return f"{sign}{num / 1_000:.1f}K"
    return f"{sign}{int(num)}"

def get_platform_color(platform):
    """Return platform brand color or default."""
    return PLATFORM_COLORS.get(platform, "#818CF8")

def apply_chart_theme(fig):
    """Apply consistent sleek dark aesthetic to Plotly figures."""
    fig.update_layout(
        template="plotly_dark",
        paper_bgcolor="rgba(15, 23, 42, 0.4)",
        plot_bgcolor="rgba(15, 23, 42, 0.4)",
        margin=dict(l=20, r=20, t=45, b=20),
        font=dict(family="Inter, system-ui, sans-serif", color="#CBD5E1", size=12),
        hoverlabel=dict(
            bgcolor="#1E293B",
            font_size=12,
            font_family="Inter, sans-serif"
        ),
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.02,
            xanchor="right",
            x=1,
            bgcolor="rgba(0,0,0,0)"
        )
    )
    fig.update_xaxes(showgrid=True, gridcolor="rgba(255, 255, 255, 0.06)", zeroline=False)
    fig.update_yaxes(showgrid=True, gridcolor="rgba(255, 255, 255, 0.06)", zeroline=False)
    return fig


# ---------------------------------------------------------
# 3. LOAD DATA & INITIAL VALIDATION
# ---------------------------------------------------------
raw_df = load_data_from_db()

# Auto-seed trigger if database is completely empty
if len(raw_df) == 0:
    st.markdown("""
        <div style="background: linear-gradient(135deg, rgba(99, 102, 241, 0.15), rgba(15, 23, 42, 0.8));
                    border: 1px solid rgba(99, 102, 241, 0.3); border-radius: 16px; padding: 36px; text-align: center; margin: 40px 0;">
            <h2 style="color: #F8FAFC; margin-bottom: 8px;">🚀 Welcome to CreatorPulse Social Dashboard</h2>
            <p style="color: #94A3B8; font-size: 1.05rem; max-width: 620px; margin: 0 auto 24px auto;">
                Your analytics database is currently fresh and empty. You can instantly load rich multi-creator demonstration data (6 creators, 6 platforms, 90+ days) or generate customized datasets.
            </p>
        </div>
    """, unsafe_allow_html=True)
    
    col_c1, col_c2, col_c3 = st.columns([1, 2, 1])
    with col_c2:
        if st.button("✨ Load Expanded Demo Dataset (6 Creators • 6 Platforms • 90+ Days)", use_container_width=True, type="primary"):
            imported = seed_sample_data(clear_first=True)
            if imported > 0:
                st.success(f"Successfully loaded {imported:,} historical snapshot records across Alice, Bob, Charlie, Diana, Evan, and Fiona!")
                st.rerun()
            else:
                st.error("Sample dataset file not found in data/sample_data.csv. Please upload a CSV via Data Studio.")
    st.stop()

# Ensure datetime parsing & sorting
raw_df['date'] = pd.to_datetime(raw_df['date'])
raw_df = raw_df.sort_values(by=['creator', 'platform', 'date']).reset_index(drop=True)

# Prompt 1-click upgrade if existing database only has legacy small demo data (<= 300 records)
if len(raw_df) <= 300:
    up_c1, up_c2 = st.columns([3, 1])
    with up_c1:
        st.info(f"💡 **Rich Demo Dataset Available**: Currently showing legacy demo data ({len(raw_df)} records). An expanded dataset with 6 creators (Alice, Bob, Charlie, Diana, Evan, Fiona), 6 platforms, viral surges, and 90+ days of snapshots is ready.")
    with up_c2:
        if st.button("⚡ Upgrade to Rich Demo Dataset", type="primary", use_container_width=True):
            imported = seed_sample_data(clear_first=True)
            st.success(f"Successfully loaded {imported:,} rich records!")
            st.rerun()


# ---------------------------------------------------------
# 4. SIDEBAR FILTERS & CONTROLS
# ---------------------------------------------------------
with st.sidebar:
    st.markdown("""
        <div style="display: flex; align-items: center; gap: 10px; margin-bottom: 16px;">
            <div style="background: #6366F1; width: 36px; height: 36px; border-radius: 8px; display: flex; align-items: center; justify-content: center; font-size: 20px;">📈</div>
            <div>
                <h3 style="margin: 0; padding: 0; font-size: 1.15rem; font-weight: 700; color: #F8FAFC;">CreatorPulse</h3>
                <span style="font-size: 0.72rem; color: #94A3B8;">AUDIENCE INTELLIGENCE</span>
            </div>
        </div>
    """, unsafe_allow_html=True)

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
    st.caption("💡 Tip: Navigate between tabs above to view Executive KPIs, Velocity Trends, Creator Comparisons, or the Data Studio.")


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
    st.warning("⚠️ No records match the selected date range and filters. Please broaden your selection in the sidebar.")
    st.stop()

# --- Granular Account-Level Metrics ---
# To avoid flawed summing across dates, we identify each account's earliest & latest values in the window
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
    
    account_summaries.append({
        'creator': creator_name,
        'platform': platform_name,
        'username': user_handle,
        'earliest_date': earliest_row['date'].strftime('%Y-%m-%d'),
        'latest_date': latest_row['date'].strftime('%Y-%m-%d'),
        'start_followers': earliest_f,
        'latest_followers': latest_f,
        'net_growth': net_growth,
        'growth_pct': growth_pct,
        'daily_velocity': daily_velocity,
        'latest_following': latest_row['following'],
        'latest_posts': latest_row['posts'],
        'ff_ratio': (latest_f / latest_row['following']) if latest_row['following'] > 0 else None,
        'followers_per_post': (latest_f / latest_row['posts']) if latest_row['posts'] > 0 else None,
        'peak_followers': group['followers'].max(),
        'lowest_followers': group['followers'].min()
    })

acc_summary_df = pd.DataFrame(account_summaries)

# --- Executive Top-Level Totals ---
total_current_followers = acc_summary_df['latest_followers'].sum()
total_start_followers = acc_summary_df['start_followers'].sum()
total_net_growth = total_current_followers - total_start_followers
overall_growth_pct = (total_net_growth / total_start_followers * 100) if total_start_followers > 0 else 0.0

total_days_selected = max(1, (end_date - start_date).days)
overall_daily_velocity = total_net_growth / total_days_selected

# Dominant & Fastest Platforms
platform_agg = acc_summary_df.groupby('platform').agg(
    current_followers=('latest_followers', 'sum'),
    net_growth=('net_growth', 'sum'),
    start_followers=('start_followers', 'sum')
).reset_index()
platform_agg['growth_pct'] = (platform_agg['net_growth'] / platform_agg['start_followers'] * 100).replace([np.inf, -np.inf], 0).fillna(0)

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
header_col1, header_col2 = st.columns([3, 1])
with header_col1:
    creator_display_str = ", ".join(selected_creators) if len(selected_creators) <= 3 else f"{len(selected_creators)} Selected Creators"
    st.markdown(f"""
        <div style="margin-bottom: 20px;">
            <h1 style="margin: 0; font-size: 2.2rem; font-weight: 800; color: #F8FAFC;">
                Performance Intelligence Hub
            </h1>
            <p style="margin: 4px 0 0 0; color: #94A3B8; font-size: 0.98rem;">
                Audience footprint and growth trajectory for <span style="color: #A5B4FC; font-weight: 600;">{creator_display_str}</span> 
                across <span style="color: #A5B4FC; font-weight: 600;">{len(selected_platforms)} social channels</span>.
            </p>
        </div>
    """, unsafe_allow_html=True)

with header_col2:
    st.markdown(f"""
        <div style="text-align: right; padding-top: 10px;">
            <span class="badge-pill">📅 {start_date.strftime('%b %d')} - {end_date.strftime('%b %d, %Y')}</span>
            <div style="color: #64748B; font-size: 0.78rem; margin-top: 6px;">Window: {total_days_selected} Days</div>
        </div>
    """, unsafe_allow_html=True)

# KPI Scorecard Row 1
kpi1, kpi2, kpi3, kpi4 = st.columns(4)
with kpi1:
    growth_symbol = "▲" if total_net_growth >= 0 else "▼"
    st.metric(
        label="Total Active Followers",
        value=format_number(total_current_followers),
        delta=f"{growth_symbol} {format_number(total_net_growth)} ({overall_growth_pct:+.1f}%)"
    )

with kpi2:
    st.metric(
        label="Daily Growth Velocity",
        value=f"{overall_daily_velocity:+.1f} / day",
        delta=f"Over {total_days_selected} days"
    )

with kpi3:
    st.metric(
        label="Dominant Platform",
        value=top_platform_row['platform'],
        delta=f"{format_number(top_platform_row['current_followers'])} ({top_platform_row['current_followers']/total_current_followers*100:.1f}% share)"
    )

with kpi4:
    st.metric(
        label="Fastest Growing Channel",
        value=fastest_growing_row['platform'],
        delta=f"{fastest_growing_row['growth_pct']:+.1f}% expansion"
    )

# KPI Scorecard Row 2: Engagement & Spike Highlights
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
        value=format_number(avg_fpp) if avg_fpp > 0 else "N/A",
        delta="Content Authority Rate"
    )

with kpi7:
    st.metric(
        label="Peak Surge Date",
        value=best_surge_date,
        delta=f"+{format_number(best_surge_val)} peak single-day gain" if best_surge_val > 0 else "No single day spike"
    )

with kpi8:
    st.metric(
        label="Monitored Channels",
        value=f"{len(acc_summary_df)} Accounts",
        delta=f"{len(selected_creators)} Creators • {len(selected_platforms)} Platforms"
    )

st.markdown("<div style='height: 18px;'></div>", unsafe_allow_html=True)


# ---------------------------------------------------------
# 7. MULTI-TAB DASHBOARD SUITE
# ---------------------------------------------------------
tab_overview, tab_trends, tab_comparison, tab_explorer, tab_studio = st.tabs([
    "📊 Executive Overview",
    "📈 Velocity & Milestones",
    "⚔️ Creator Benchmark",
    "🔍 Account Deep-Dive",
    "⚙️ Data Studio & CSV"
])

# =========================================================
# TAB 1: EXECUTIVE OVERVIEW
# =========================================================
with tab_overview:
    st.markdown("### 🌐 Cross-Channel Audience Footprint")
    
    # Row 1: Line Chart + Platform Share Donut
    c_left, c_right = st.columns([2, 1])
    
    with c_left:
        # Multi-Platform Historical Trajectory
        platform_time_df = filtered_df.groupby(['date', 'platform'])['followers'].sum().reset_index()
        fig_time = px.line(
            platform_time_df,
            x='date',
            y='followers',
            color='platform',
            color_discrete_map=PLATFORM_COLORS,
            markers=True,
            title="Follower Trajectory by Platform"
        )
        fig_time.update_traces(line=dict(width=3), marker=dict(size=6))
        apply_chart_theme(fig_time)
        fig_time.update_layout(yaxis_title="Follower Count", xaxis_title="Date")
        st.plotly_chart(fig_time, use_container_width=True)

    with c_right:
        # Platform Distribution Donut
        fig_donut = px.pie(
            platform_agg,
            names='platform',
            values='current_followers',
            color='platform',
            color_discrete_map=PLATFORM_COLORS,
            hole=0.55,
            title="Audience Share by Platform"
        )
        fig_donut.update_traces(textposition='inside', textinfo='percent+label')
        apply_chart_theme(fig_donut)
        st.plotly_chart(fig_donut, use_container_width=True)

    # Row 2: Cumulative Area Growth & Performance Matrix
    c_area, c_matrix = st.columns([1, 1])
    
    with c_area:
        # Stacked Area Audience Expansion
        fig_area = px.area(
            platform_time_df,
            x='date',
            y='followers',
            color='platform',
            color_discrete_map=PLATFORM_COLORS,
            title="Cumulative Ecosystem Expansion"
        )
        apply_chart_theme(fig_area)
        fig_area.update_layout(yaxis_title="Combined Followers", xaxis_title="Date")
        st.plotly_chart(fig_area, use_container_width=True)

    with c_matrix:
        # Platform Performance Summary Table
        st.markdown("<h4 style='color: #F8FAFC; margin-bottom: 8px;'>Platform Growth Scorecard</h4>", unsafe_allow_html=True)
        display_platform_df = platform_agg.copy()
        display_platform_df['Audience Share'] = (display_platform_df['current_followers'] / total_current_followers * 100).round(1).astype(str) + "%"
        display_platform_df['Growth Rate'] = display_platform_df['growth_pct'].apply(lambda x: f"{x:+.2f}%")
        display_platform_df['Net Gained'] = display_platform_df['net_growth'].apply(lambda x: f"{x:+,d}")
        display_platform_df['Current Followers'] = display_platform_df['current_followers'].apply(lambda x: f"{x:,d}")
        display_platform_df = display_platform_df[['platform', 'Current Followers', 'Net Gained', 'Growth Rate', 'Audience Share']]
        display_platform_df.columns = ['Platform', 'Current Followers', 'Net Gained', 'Growth %', 'Share']
        
        st.dataframe(display_platform_df, hide_index=True, use_container_width=True)


# =========================================================
# TAB 2: VELOCITY & MILESTONE FORECASTING
# =========================================================
with tab_trends:
    st.markdown("### 🚀 Momentum, Volatility & Milestone Trajectory")

    # Day-over-Day Net Follower Gain with 7-Day Rolling Trend
    fig_dod = go.Figure()
    
    # Net Gain Bars (colored green for gain, red for loss)
    bar_colors = ["#10B981" if val >= 0 else "#EF4444" for val in daily_total_df['daily_net_gain']]
    fig_dod.add_trace(go.Bar(
        x=daily_total_df['date'],
        y=daily_total_df['daily_net_gain'],
        name="Net Daily Change",
        marker_color=bar_colors,
        opacity=0.85
    ))
    
    # Rolling 7-day Average Trend line
    fig_dod.add_trace(go.Scatter(
        x=daily_total_df['date'],
        y=daily_total_df['7d_rolling_avg'],
        name="7-Day Rolling Trend",
        line=dict(color="#F59E0B", width=3)
    ))
    
    fig_dod.update_layout(title="Day-over-Day Follower Change & Momentum (7-Day Average)")
    apply_chart_theme(fig_dod)
    fig_dod.update_layout(yaxis_title="Net New Followers", xaxis_title="Date")
    st.plotly_chart(fig_dod, use_container_width=True)

    # Milestone Projection Module
    st.markdown("#### 🎯 Next Milestone Calculator")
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
            est_date = (datetime.now().date() + timedelta(days=days_to_target)).strftime('%B %d, %Y')
            velocity_note = f"At current velocity (+{overall_daily_velocity:.1f}/day), expected on **{est_date}** ({days_to_target} days)."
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
            top_spikes_display['Date'] = top_spikes_display['date'].dt.strftime('%A, %b %d, %Y')
            top_spikes_display['Followers Gained'] = top_spikes_display['daily_net_gain'].apply(lambda x: f"+{int(x):,d}")
            top_spikes_display = top_spikes_display[['Date', 'Followers Gained']]
            st.dataframe(top_spikes_display, hide_index=True, use_container_width=True)
        else:
            st.info("No single positive surge days recorded.")


# =========================================================
# TAB 3: CREATOR BENCHMARK & COMPARISON
# =========================================================
with tab_comparison:
    st.markdown("### ⚔️ Side-by-Side Creator Benchmarking")
    
    if len(selected_creators) < 2:
        st.info("💡 You currently have 1 creator selected. Select 2 or more creators from the sidebar filter to enable comparative benchmarking!")
    
    # Creator Aggregate Performance (Accurately comparing LATEST snapshots per creator)
    creator_summary = acc_summary_df.groupby('creator').agg(
        total_followers=('latest_followers', 'sum'),
        start_followers=('start_followers', 'sum'),
        net_growth=('net_growth', 'sum'),
        accounts_count=('platform', 'count')
    ).reset_index()
    creator_summary['growth_rate'] = (creator_summary['net_growth'] / creator_summary['start_followers'] * 100).replace([np.inf, -np.inf], 0).fillna(0)
    creator_summary['daily_velocity'] = creator_summary['net_growth'] / total_days_selected

    col_bench1, col_bench2 = st.columns(2)

    with col_bench1:
        # Latest Audience Head-to-Head
        fig_creators = px.bar(
            creator_summary,
            x='creator',
            y='total_followers',
            color='creator',
            text_auto='.2s',
            title="Total Active Followers by Creator (Latest Snapshot)"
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
            title="Net Followers Gained in Selected Window"
        )
        apply_chart_theme(fig_growth_c)
        fig_growth_c.update_layout(yaxis_title="Net Gain", xaxis_title="Creator")
        st.plotly_chart(fig_growth_c, use_container_width=True)

    # Platform Presence Heatmap / Grouped Bar
    creator_platform_pivot = acc_summary_df.pivot_table(
        index='creator',
        columns='platform',
        values='latest_followers',
        aggfunc='sum',
        fill_value=0
    ).reset_index()
    
    st.markdown("#### Platform Footprint Breakdown")
    fig_grouped = px.bar(
        acc_summary_df,
        x='creator',
        y='latest_followers',
        color='platform',
        barmode='group',
        color_discrete_map=PLATFORM_COLORS,
        title="Channel Comparison across Creators"
    )
    apply_chart_theme(fig_grouped)
    fig_grouped.update_layout(yaxis_title="Followers", xaxis_title="Creator")
    st.plotly_chart(fig_grouped, use_container_width=True)

    # Benchmark Leaderboard Table
    st.markdown("#### Benchmarking Scorecard")
    bench_table = creator_summary.copy()
    bench_table['Current Followers'] = bench_table['total_followers'].apply(lambda x: f"{x:,d}")
    bench_table['Net Gain'] = bench_table['net_growth'].apply(lambda x: f"{x:+,d}")
    bench_table['Growth Rate'] = bench_table['growth_rate'].apply(lambda x: f"{x:+.1f}%")
    bench_table['Velocity'] = bench_table['daily_velocity'].apply(lambda x: f"{x:+.1f}/day")
    bench_table = bench_table[['creator', 'Current Followers', 'Net Gain', 'Growth Rate', 'Velocity', 'accounts_count']]
    bench_table.columns = ['Creator', 'Total Followers', 'Net Gain', 'Growth %', 'Daily Velocity', 'Active Accounts']
    st.dataframe(bench_table, hide_index=True, use_container_width=True)


# =========================================================
# TAB 4: ACCOUNT DRILL-DOWN & DIAGNOSTICS
# =========================================================
with tab_explorer:
    st.markdown("### 🔍 Single Account Deep-Dive & Inspection")
    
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

        # Single Account KPI Cards
        akpi1, akpi2, akpi3, akpi4 = st.columns(4)
        with akpi1:
            st.metric(
                label="Latest Followers",
                value=f"{selected_row['latest_followers']:,d}",
                delta=f"{selected_row['net_growth']:+,d} ({selected_row['growth_pct']:+.1f}%)"
            )
        with akpi2:
            st.metric(
                label="Historical Peak",
                value=f"{selected_row['peak_followers']:,d}",
                delta="All-time high"
            )
        with akpi3:
            ff = selected_row['ff_ratio']
            st.metric(
                label="F/F Ratio",
                value=f"{ff:.1f}x" if ff is not None else "N/A",
                delta=f"Following: {selected_row['latest_following']}"
            )
        with akpi4:
            fpp = selected_row['followers_per_post']
            st.metric(
                label="Followers / Post",
                value=f"{int(fpp):,d}" if fpp is not None else "N/A",
                delta=f"Total Posts: {selected_row['latest_posts']}"
            )

        # Single Account Growth Chart
        fig_single = px.area(
            single_df,
            x='date',
            y='followers',
            title=f"Follower Trajectory: {selected_row['creator']} on {selected_row['platform']} (@{selected_row['username']})",
            color_discrete_sequence=[get_platform_color(selected_row['platform'])]
        )
        apply_chart_theme(fig_single)
        st.plotly_chart(fig_single, use_container_width=True)

        # Granular Historical Snapshots Log
        st.markdown("#### Historical Records Log")
        display_single = single_df[['date', 'followers', 'following', 'posts']].copy()
        display_single['date'] = display_single['date'].dt.strftime('%Y-%m-%d')
        display_single['daily_change'] = display_single['followers'].diff().fillna(0).apply(lambda x: f"{int(x):+,d}")
        display_single.columns = ['Date', 'Followers', 'Following', 'Posts Count', 'Daily Change']
        st.dataframe(display_single, hide_index=True, use_container_width=True)


# =========================================================
# TAB 5: DATA STUDIO & CSV MANAGEMENT
# =========================================================
with tab_studio:
    st.markdown("### ⚙️ Data Studio & Management Center")
    st.markdown("Add creators, connect social accounts, log follower snapshots, or import datasets via CSV.")

    st_col1, st_col2 = st.columns([1, 1])

    with st_col1:
        st.markdown("#### 📁 CSV Import & Export")
        uploaded_file = st.file_uploader("Upload CSV File", type=["csv"], help="Expected columns: creator, platform, username, date, followers, [optional: following, posts]")
        
        if uploaded_file is not None:
            try:
                import_preview = pd.read_csv(uploaded_file)
                st.markdown("**Preview Uploaded File:**")
                st.dataframe(import_preview.head(3), use_container_width=True)
                
                required_cols = ['creator', 'platform', 'username', 'date', 'followers']
                if all(col in import_preview.columns for col in required_cols):
                    if st.button("🚀 Confirm & Import Records into Database", type="primary"):
                        count = import_csv_data(import_preview)
                        st.success(f"✅ Successfully imported {count} records!")
                        st.rerun()
                else:
                    st.error(f"❌ Missing required columns. Must include: {', '.join(required_cols)}")
            except Exception as e:
                st.error(f"Error parsing CSV: {e}")

        # Quick Seed Button
        st.markdown("---")
        st.markdown("#### ⚡ Quick Seed Sample Data")
        if st.button("Load Expanded Demo Dataset (Alice, Bob, Charlie, Diana, Evan, Fiona • 6 Platforms)"):
            c = seed_sample_data(clear_first=True)
            if c > 0:
                st.success(f"Loaded {c:,} records from data/sample_data.csv!")
                st.rerun()
            else:
                st.warning("Sample dataset not found or already loaded.")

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
                        st.error("Please select at least one creator and one platform.")
                    else:
                        from generate_data import generate_dataset, save_to_csv
                        with st.spinner("Generating synthetic audience trajectories..."):
                            gen_df = generate_dataset(
                                creators=gen_creators,
                                platforms=gen_platforms,
                                start_date=str(gen_start_date),
                                days=gen_days,
                                surge_prob=gen_surge_prob / 100.0,
                                seed=int(gen_seed)
                            )
                            if gen_update_sample_csv:
                                sample_file = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "sample_data.csv")
                                save_to_csv(gen_df, sample_file)

                            if gen_clear_db:
                                clear_all_data()
                            imported_count = import_csv_data(gen_df)
                            st.success(f"✅ Generated and loaded {imported_count:,} snapshots across {len(gen_creators)} creators & {len(gen_platforms)} channels!")
                            st.rerun()

        # Export active filtered view
        st.markdown("---")
        st.markdown("#### 💾 Export Current View")
        csv_download = filtered_df.to_csv(index=False).encode('utf-8')
        st.download_button(
            label="📥 Download Filtered Data as CSV",
            data=csv_download,
            file_name=f"creator_analytics_{start_date}_{end_date}.csv",
            mime="text/csv",
            use_container_width=True
        )

    with st_col2:
        st.markdown("#### ✍️ Manual Data Entry")
        
        # 1. Add Creator
        with st.expander("➕ Add New Creator", expanded=False):
            with st.form("manual_add_creator", clear_on_submit=True):
                new_c_name = st.text_input("Creator Name", placeholder="e.g., Sarah Jenkins")
                if st.form_submit_button("Save Creator"):
                    if new_c_name.strip():
                        if add_creator(new_c_name):
                            st.success(f"Creator '{new_c_name}' added!")
                            st.rerun()
                        else:
                            st.warning("Creator already exists.")
                    else:
                        st.error("Name cannot be empty.")

        # 2. Add Social Account
        all_db_creators = get_all_creators()
        with st.expander("➕ Connect Social Account", expanded=False):
            if all_db_creators:
                with st.form("manual_add_account", clear_on_submit=True):
                    chosen_c = st.selectbox("Select Creator", all_db_creators)
                    new_plat = st.selectbox("Platform", ["Instagram", "Twitter", "YouTube", "TikTok", "LinkedIn", "Other"])
                    new_user = st.text_input("Handle / Username (without @)", placeholder="e.g., sarah_official")
                    if st.form_submit_button("Save Account"):
                        if new_user.strip():
                            res = add_account(chosen_c, new_plat, new_user.strip())
                            if res == "duplicate":
                                st.warning("Account already exists.")
                            elif res:
                                st.success("Account connected!")
                                st.rerun()
                            else:
                                st.error("Failed to connect account.")
                        else:
                            st.error("Username cannot be empty.")
            else:
                st.info("Add a creator first.")

        # 3. Record Snapshot
        all_db_accounts = get_all_accounts()
        with st.expander("➕ Log Follower Snapshot", expanded=True):
            if all_db_accounts:
                acc_labels = [f"{a[1]} • {a[2]} (@{a[3]})" for a in all_db_accounts]
                with st.form("manual_add_snapshot", clear_on_submit=True):
                    chosen_acc_idx = st.selectbox("Select Account", range(len(acc_labels)), format_func=lambda i: acc_labels[i])
                    snap_date = st.date_input("Date", value=datetime.now().date())
                    snap_followers = st.number_input("Followers Count", min_value=0, step=100)
                    snap_following = st.number_input("Following Count (Optional)", min_value=0, step=10, value=0)
                    snap_posts = st.number_input("Total Posts (Optional)", min_value=0, step=1, value=0)
                    
                    if st.form_submit_button("Save Snapshot"):
                        target_acc_id = all_db_accounts[chosen_acc_idx][0]
                        if add_snapshot(target_acc_id, str(snap_date), snap_followers, snap_following, snap_posts):
                            st.success(f"Snapshot recorded for {acc_labels[chosen_acc_idx]}!")
                            st.rerun()
                        else:
                            st.error("Failed to save snapshot.")
            else:
                st.info("Add an account first before recording snapshots.")

        # 4. Danger Zone: Reset Database
        with st.expander("⚠️ Database Maintenance & Reset"):
            st.warning("Clear all database records to start fresh.")
            if st.button("🚨 Reset / Clear All Database Records"):
                clear_all_data()
                st.success("Database cleared!")
                st.rerun()
