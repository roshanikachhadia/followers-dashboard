"""
_verify_tmp.py
Step 71 Verification: Read database data into Pandas using a SQL query.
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

    # 5. Your modification: Filter and count Youtube snapshots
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

if __name__ == "__main__":
    verify_db_to_pandas()
    test_csv_import()


