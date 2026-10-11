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

    # 5. Your modification: Filter and count Instagram snapshots
    instagram_rows = df[df['platform'] == 'Instagram']
    print(f"\n👉 Instagram snapshots found: {len(instagram_rows)}")

    print("\n✅ SUCCESS: Database records successfully loaded into Pandas DataFrame!")
    print("   Dashboard charts in app.py can now consume this data.")

if __name__ == "__main__":
    verify_db_to_pandas()

