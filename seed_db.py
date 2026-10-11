"""
seed_db.py
Script to populate the SQLite database with records from data/sample_data.csv.
"""
import os
import sys
import pandas as pd
from database import create_tables, import_csv_data

def main():
    print("Initializing database tables...")
    create_tables()

    base_dir = os.path.dirname(os.path.abspath(__file__))
    csv_path = os.path.join(base_dir, "data", "sample_data.csv")

    if not os.path.exists(csv_path) or os.path.getsize(csv_path) < 100:
        print(f"Sample data file not found or empty at {csv_path}. Generating default rich dataset...")
        from generate_data import generate_dataset, save_to_csv
        df = generate_dataset()
        save_to_csv(df, csv_path)
    else:
        print(f"Reading sample data from {csv_path}...")
        df = pd.read_csv(csv_path)

    count = import_csv_data(df)
    creators = df['creator'].nunique()
    platforms = df['platform'].nunique()
    print(f"Successfully loaded {count:,} snapshot records ({creators} creators, {platforms} platforms) into followers_data.db!")

if __name__ == "__main__":
    main()
