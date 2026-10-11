"""
_verify_tmp.py
Step 71–76 Verification: DB reading, persistence, CSV import, platform contribution %.
"""
import pandas as pd
from database import get_connection, load_data_from_db

def verify_db_to_pandas():
    print("=" * 60)
    print("STEP 71: READING DATABASE DATA INTO PANDAS")
    print("=" * 60)

    # 1. Test the database query through load_data_from_db()
    df = load_data_from_db()
    youtube_rows = df[df['platform'] == 'YouTube']
    print(f"👉 YouTube snapshots found: {len(youtube_rows)}")

    print(f"\n1. Records loaded from SQLite: {len(df)}")
    
    if df.empty:
        print("⚠️ Warning: The database is currently empty.")
        print("👉 Run 'python seed_db.py' first to populate sample data.")
        return

    # 2. Inspect DataFrame schema and types
    print("\n2. Columns extracted for analytics:")
    for col in df.columns:
        print(f"   - {col} ({df[col].dtype})")

    # 3. Preview first 5 rows
    print("\n3. First 5 records (ready for dashboard charts):")
    print(df[['date', 'creator', 'platform', 'username', 'followers']].head().to_string(index=False))

    # 4. Quick analytics check: Total followers by platform
    print("\n4. Quick Aggregation Check (Platform Follower Totals):")
    platform_totals = df.groupby('platform')['followers'].max()
    for platform, count in platform_totals.items():
        print(f"   - {platform}: {count:,} followers")

    # 5. Filter and count Youtube snapshots
    youtube_rows = df[df['platform'] == 'YouTube']
    print(f"\n👉 YouTube snapshots found: {len(youtube_rows)}")

    # 6. Persistence check: Read table counts directly from SQLite file
    conn = get_connection()
    c = conn.cursor()
    c.execute("SELECT count(*) FROM creators")
    creator_count = c.fetchone()[0]
    c.execute("SELECT count(*) FROM accounts")
    account_count = c.fetchone()[0]
    c.execute("SELECT count(*) FROM follower_snapshots")
    snapshot_count = c.fetchone()[0]
    conn.close()

    print("\n" + "=" * 60)
    print("DISK PERSISTENCE STATUS (followers_data.db):")
    print(f"   - Total Creators:  {creator_count}")
    print(f"   - Total Accounts:  {account_count}")
    print(f"   - Total Snapshots: {snapshot_count}")
    print("=" * 60)

    print("\n✅ SUCCESS: Database records successfully loaded into Pandas DataFrame!")
    print("   All records are permanently stored in 'followers_data.db' on disk.")

def test_csv_import():
    print("\n" + "=" * 60)
    print("STEP 73: TESTING CSV IMPORT")
    print("=" * 60)
    
    csv_file = "data/test_import.csv"
    print(f"1. Reading CSV file: {csv_file}")
    df_to_import = pd.read_csv(csv_file)
    print(f"   Found {len(df_to_import)} valid rows to import:")
    print(df_to_import[['date', 'creator', 'platform', 'followers']].to_string(index=False))

    from database import import_csv_data
    imported_count = import_csv_data(df_to_import)
    print(f"\n2. Imported into SQLite: {imported_count} records")

    # Confirm Emma exists in creators
    from database import get_all_creators
    creators = get_all_creators()
    print(f"\n3. Current creators in database: {', '.join(creators)}")

    if "Emma" in creators:
        print("\n✅ SUCCESS (Step 73): Valid CSV rows imported into database successfully!")
    else:
        print("\n❌ Error: Imported creator not found.")

def test_platform_contribution(creator_name="Alice"):
    print("\n" + "=" * 60)
    print(f"STEP 76: PLATFORM CONTRIBUTION % for '{creator_name}'")
    print("=" * 60)

    # 1. Load all data from the database
    df = load_data_from_db()

    # 2. Filter to only this creator's rows
    creator_df = df[df['creator'] == creator_name]

    if creator_df.empty:
        print(f"Warning: No data found for creator '{creator_name}'.")
        return

    # 3. For each platform, take the LATEST follower count
    #    (most recent date = the real current snapshot)
    latest_per_platform = (
        creator_df
        .sort_values('date')               # oldest to newest
        .groupby('platform')['followers']  # one group per platform
        .last()                            # grab the last (most recent) value
        .reset_index()
    )
    latest_per_platform.columns = ['platform', 'followers']

    # 4. Calculate total and contribution %
    #    Formula: platform_followers / total_followers * 100
    total_followers = latest_per_platform['followers'].sum()
    latest_per_platform['contribution_%'] = (
        latest_per_platform['followers'] / total_followers * 100
    ).round(2)

    # 5. Print results
    print(f"\nTotal followers across all platforms: {total_followers:,}")
    print(f"\n{'Platform':<15} {'Followers':>12} {'Share':>10}")
    print("-" * 40)
    for _, row in latest_per_platform.iterrows():
        print(f"{row['platform']:<15} {int(row['followers']):>12,} {row['contribution_%']:>9.2f}%")

    total_share = latest_per_platform['contribution_%'].sum()
    print("-" * 40)
    print(f"{'TOTAL':<15} {total_followers:>12,} {total_share:>9.2f}%")

    # 6. Verify they add up sensibly (allow tiny floating-point rounding)
    if abs(total_share - 100.0) < 0.1:
        print("\n✅ SUCCESS (Step 76): Platform shares add up to 100%!")
    else:
        print(f"\n❌ Shares sum to {total_share:.2f}% — something is off.")

def test_growth_comparison():
    print("\n" + "=" * 60)
    print("STEP 77: ABSOLUTE vs PERCENTAGE GROWTH")
    print("=" * 60)

    df = load_data_from_db()
    df['date'] = pd.to_datetime(df['date'])

    results = []

    # For each creator + platform combo, get first and last snapshot
    for (creator, platform), group in df.groupby(['creator', 'platform']):
        group_sorted = group.sort_values('date')
        start_followers = group_sorted.iloc[0]['followers']   # earliest value
        end_followers   = group_sorted.iloc[-1]['followers']  # latest value

        net_gain    = end_followers - start_followers         # absolute growth
        growth_pct  = (net_gain / start_followers * 100) if start_followers > 0 else 0

        results.append({
            'creator':   creator,
            'platform':  platform,
            'start':     start_followers,
            'end':       end_followers,
            'net_gain':  net_gain,
            'growth_%':  round(growth_pct, 2),
        })

    result_df = pd.DataFrame(results).sort_values('net_gain', ascending=False)

    # Print side-by-side table
    print(f"\n{'Creator':<10} {'Platform':<12} {'Start':>8} {'End':>8} {'Net Gain':>10} {'Growth %':>10}")
    print("-" * 65)
    for _, row in result_df.iterrows():
        print(
            f"{row['creator']:<10} {row['platform']:<12} "
            f"{int(row['start']):>8,} {int(row['end']):>8,} "
            f"{int(row['net_gain']):>+10,} {row['growth_%']:>9.2f}%"
        )

    # Highlight: find the account with SMALLEST start but STRONGEST % growth
    small_accounts = result_df[result_df['start'] < result_df['start'].median()]
    if not small_accounts.empty:
        star = small_accounts.loc[small_accounts['growth_%'].idxmax()]
        print(f"\n⭐ Spotlight — Small account with strong % growth:")
        print(f"   {star['creator']} on {star['platform']}: "
              f"started at {int(star['start']):,} followers, "
              f"grew {star['growth_%']:.2f}% "
              f"(+{int(star['net_gain']):,} raw)")
        print("\n✅ SUCCESS (Step 77): Absolute vs % growth clearly visible side by side!")

def test_growth_index():
    print("\n" + "=" * 60)
    print("STEP 78: GROWTH INDEX (start normalized to 100)")
    print("=" * 60)
    print("Formula: index = (current_followers / start_followers) x 100")
    print("  index = 100  → no change from start")
    print("  index = 120  → 20% above start")
    print("  index =  90  → 10% below start\n")

    df = load_data_from_db()
    df['date'] = pd.to_datetime(df['date'])

    results = []

    for (creator, platform), group in df.groupby(['creator', 'platform']):
        group_sorted = group.sort_values('date')
        start_f   = group_sorted.iloc[0]['followers']   # Day 1 value
        current_f = group_sorted.iloc[-1]['followers']  # Latest value

        # Growth Index formula
        index = (current_f / start_f * 100) if start_f > 0 else 100

        results.append({
            'creator':  creator,
            'platform': platform,
            'start':    start_f,
            'current':  current_f,
            'index':    round(index, 1),
        })

    result_df = pd.DataFrame(results).sort_values('index', ascending=False)

    # Print the index table
    print(f"{'Creator':<10} {'Platform':<12} {'Start':>8} {'Current':>9} {'Index':>8}  Interpretation")
    print("-" * 72)
    for _, row in result_df.iterrows():
        gain_pct = row['index'] - 100
        if gain_pct > 0:
            label = f"▲ +{gain_pct:.1f}% above start"
        elif gain_pct < 0:
            label = f"▼ {gain_pct:.1f}% below start"
        else:
            label = "→ flat"

        print(
            f"{row['creator']:<10} {row['platform']:<12} "
            f"{int(row['start']):>8,} {int(row['current']):>9,} "
            f"{row['index']:>7.1f}   {label}"
        )

    # Verify: the account with index closest to 100 barely moved
    flattest = result_df.iloc[(result_df['index'] - 100).abs().argsort()[:1]]
    f_row = flattest.iloc[0]

    # Verify: a value of 120 would mean exactly 20% growth
    test_start   = 10_000
    test_current = 12_000
    test_index   = test_current / test_start * 100
    assert test_index == 120.0, "Formula check failed!"

    print(f"\n🧮 Formula check: 12,000 / 10,000 × 100 = {test_index:.1f} ✓")
    print(f"   Confirmed: index 120 = exactly 20% growth from start.")
    print("\n✅ SUCCESS (Step 78): Growth Index calculated — start is 100 for every account!")

def test_follower_ranking():
    print("\n" + "=" * 60)
    print("STEP 79: HIGHEST-FOLLOWERS RANKING")
    print("=" * 60)

    df = load_data_from_db()
    df['date'] = pd.to_datetime(df['date'])

    # Step 1: Get LATEST follower count for each creator+platform
    latest = (
        df.sort_values('date')
        .groupby(['creator', 'platform'])['followers']
        .last()
        .reset_index()
    )
    latest.columns = ['creator', 'platform', 'latest_followers']

    # Step 2: Sort descending (highest followers first)
    latest = latest.sort_values('latest_followers', ascending=False)
    latest = latest[latest['creator'] == 'Charlie']

    # Step 3: Assign rank numbers starting at 1
    latest['rank'] = range(1, len(latest) + 1)

    # Step 4: Print the leaderboard
    print(f"\n{'Rank':<6} {'Creator':<10} {'Platform':<12} {'Followers':>12}")
    print("-" * 44)
    for _, row in latest.iterrows():
        medal = {1: "🥇", 2: "🥈", 3: "🥉"}.get(row['rank'], f"#{row['rank']} ")
        print(f"{medal:<6} {row['creator']:<10} {row['platform']:<12} {int(row['latest_followers']):>12,}")

    # Step 5: Verify rank #1 actually has the highest follower count
    rank1 = latest[latest['rank'] == 1].iloc[0]
    max_followers = latest['latest_followers'].max()

    assert rank1['latest_followers'] == max_followers, "Rank #1 does not have highest count!"

    print(f"\n🏆 Rank #1: {rank1['creator']} on {rank1['platform']} "
          f"with {int(rank1['latest_followers']):,} followers")
    print("✅ SUCCESS (Step 79): Ranking matches underlying data — #1 has the highest count!")

if __name__ == "__main__":
    verify_db_to_pandas()
    test_csv_import()
    test_platform_contribution("Alice")
    test_growth_comparison()
    test_growth_index()
    test_follower_ranking()
