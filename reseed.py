"""
reseed.py
Script to reset and reseed the SQLite database cleanly from data/sample_data.csv
or optionally generate a brand new dataset with configurable parameters.

Usage:
    python reseed.py                    # Reseed from data/sample_data.csv
    python reseed.py --generate         # Generate a brand-new dataset and reseed
    python reseed.py --days 120         # Generate 120 days and reseed
"""
import os
import sys
import argparse
import pandas as pd
from database import create_tables, clear_all_data, import_csv_data

def main():
    parser = argparse.ArgumentParser(description="Reset and reseed database.")
    parser.add_argument("--generate", action="store_true", help="Generate fresh dataset before reseeding")
    parser.add_argument("--days", type=int, default=92, help="Days to simulate if generating")
    parser.add_argument("--num-creators", type=int, default=6, help="Number of creators if generating")
    args = parser.parse_args()

    base_dir = os.path.dirname(os.path.abspath(__file__))
    csv_path = os.path.join(base_dir, "data", "sample_data.csv")

    if args.generate:
        print(f"Generating fresh dataset ({args.num_creators} creators, {args.days} days)...")
        from generate_data import generate_dataset, save_to_csv
        df = generate_dataset(num_creators=args.num_creators, days=args.days)
        save_to_csv(df, csv_path)
        print(f"Saved generated data to {csv_path}")
    else:
        if not os.path.exists(csv_path) or os.path.getsize(csv_path) < 100:
            print(f"Sample data not found or empty at {csv_path}. Auto-generating default rich dataset...")
            from generate_data import generate_dataset, save_to_csv
            df = generate_dataset()
            save_to_csv(df, csv_path)
        else:
            print(f"Reading sample data from {csv_path}...")
            df = pd.read_csv(csv_path)

    required_cols = {"creator", "platform", "username", "date", "followers"}
    missing_cols = sorted(required_cols - set(df.columns))
    if df.empty or missing_cols:
        print(
            f"Aborting reset: dataset is {'empty' if df.empty else 'missing column(s): ' + ', '.join(missing_cols)}. "
            "Existing database was left untouched."
        )
        return

    print("Resetting database tables...")
    create_tables()
    clear_all_data()
    print("Database cleared.")

    count = import_csv_data(df)
    creators = df['creator'].nunique()
    platforms = df['platform'].nunique()
    print(f"Successfully reseeded database with {count:,} snapshots across {creators} creators & {platforms} platforms!")

if __name__ == "__main__":
    main()
