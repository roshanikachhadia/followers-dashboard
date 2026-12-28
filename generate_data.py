"""
generate_data.py
Configurable Synthetic Dataset Generator for Social Media Creator Analytics.

Generates realistic multi-creator, multi-platform historical follower snapshots
including follower trajectories, following counts, posts counts, viral surges,
and platform variations.

Usage examples:
    # Generate default rich dataset (6 creators, 6 platforms, 92 days) into data/sample_data.csv:
    python generate_data.py

    # Generate custom 180-day dataset for 8 creators starting on 2024-01-01:
    python generate_data.py --start-date 2024-01-01 --days 180 --num-creators 8

    # Generate and seed directly into SQLite database:
    python generate_data.py --to-db --clear-db

    # Custom output file with high viral surge probability:
    python generate_data.py --output custom_data.csv --surge-prob 0.08 --seed 123
"""

import os
import sys
import argparse
import random
from datetime import datetime, timedelta
import pandas as pd

# Default creator profiles with distinct themes and platform presets
DEFAULT_CREATOR_PROFILES = [
    {
        "name": "Alice",
        "niche": "Tech & AI Engineering",
        "platforms": ["Twitter", "YouTube", "LinkedIn", "Threads"],
        "base_range": (35_000, 75_000),
        "growth_tier": 1.2,  # high momentum
        "post_freq": 0.45,
    },
    {
        "name": "Bob",
        "niche": "Fitness & Calisthenics",
        "platforms": ["Instagram", "TikTok", "YouTube", "Threads"],
        "base_range": (60_000, 140_000),
        "growth_tier": 1.0,
        "post_freq": 0.60,
    },
    {
        "name": "Charlie",
        "niche": "Fintech & Venture Capital",
        "platforms": ["Twitter", "LinkedIn", "YouTube", "Instagram"],
        "base_range": (20_000, 50_000),
        "growth_tier": 0.85,
        "post_freq": 0.35,
    },
    {
        "name": "Diana",
        "niche": "Digital Art & 3D Design",
        "platforms": ["Instagram", "TikTok", "YouTube", "Threads"],
        "base_range": (110_000, 260_000),
        "growth_tier": 1.4,  # viral visual content
        "post_freq": 0.50,
    },
    {
        "name": "Evan",
        "niche": "Gaming & Esports Highlights",
        "platforms": ["YouTube", "TikTok", "Twitter", "Instagram"],
        "base_range": (180_000, 420_000),
        "growth_tier": 1.15,
        "post_freq": 0.70,
    },
    {
        "name": "Fiona",
        "niche": "Culinary & Food Media",
        "platforms": ["Instagram", "TikTok", "YouTube", "LinkedIn"],
        "base_range": (45_000, 115_000),
        "growth_tier": 0.95,
        "post_freq": 0.40,
    },
    {
        "name": "George",
        "niche": "Travel & Documentary Filmmaking",
        "platforms": ["YouTube", "Instagram", "TikTok", "Twitter"],
        "base_range": (75_000, 180_000),
        "growth_tier": 1.05,
        "post_freq": 0.30,
    },
    {
        "name": "Hannah",
        "niche": "Science & Education Explainer",
        "platforms": ["YouTube", "TikTok", "LinkedIn", "Twitter"],
        "base_range": (90_000, 210_000),
        "growth_tier": 1.3,
        "post_freq": 0.40,
    }
]

ALL_AVAILABLE_PLATFORMS = [
    "Instagram", "Twitter", "TikTok", "YouTube", "LinkedIn", "Threads", "Facebook", "Pinterest"
]


def generate_dataset(
    creators=None,
    num_creators=None,
    platforms=None,
    start_date="2023-08-01",
    days=92,
    min_followers=4_000,
    max_followers=350_000,
    base_daily_growth=0.0025,
    surge_prob=0.035,
    surge_multiplier=12.0,
    churn_prob=0.05,
    seed=42
):
    """
    Generate synthetic multi-creator social follower snapshots.

    Returns:
        pd.DataFrame with columns:
        [date, creator, platform, username, followers, following, posts]
    """
    if seed is not None:
        random.seed(seed)

    # 1. Parse date parameters
    if isinstance(start_date, str):
        start_dt = datetime.strptime(start_date, "%Y-%m-%d")
    else:
        start_dt = start_date

    # 2. Determine Creators to include
    selected_profiles = []
    if creators:
        # User supplied explicit creator names
        for c_name in creators:
            existing = next((p for p in DEFAULT_CREATOR_PROFILES if p["name"].lower() == c_name.lower()), None)
            if existing:
                selected_profiles.append(existing)
            else:
                selected_profiles.append({
                    "name": c_name.strip(),
                    "niche": "Content Creator",
                    "platforms": platforms or ["Instagram", "Twitter", "YouTube", "TikTok"],
                    "base_range": (min_followers, max_followers),
                    "growth_tier": 1.0,
                    "post_freq": 0.45,
                })
    elif num_creators is not None:
        num = max(1, min(num_creators, len(DEFAULT_CREATOR_PROFILES)))
        selected_profiles = DEFAULT_CREATOR_PROFILES[:num]
    else:
        # Default: first 6 creators (Alice, Bob, Charlie, Diana, Evan, Fiona)
        selected_profiles = DEFAULT_CREATOR_PROFILES[:6]

    # Filter platforms if user specified custom platform subset
    target_platforms = platforms if platforms else None

    records = []

    # 3. Simulate accounts and trajectories for each creator
    for profile in selected_profiles:
        c_name = profile["name"]
        c_platforms = [p for p in profile["platforms"] if (not target_platforms or p in target_platforms)]
        if not c_platforms and target_platforms:
            c_platforms = target_platforms[:3]

        growth_multiplier = profile.get("growth_tier", 1.0)
        post_frequency = profile.get("post_freq", 0.4)

        for platform in c_platforms:
            handle = f"{c_name.lower()}_{platform.lower()}"

            # Initial baseline followers
            p_low, p_high = profile.get("base_range", (min_followers, max_followers))
            # Vary platform weighting slightly
            plat_factor = {
                "TikTok": 1.25,
                "YouTube": 1.10,
                "Instagram": 1.0,
                "Twitter": 0.85,
                "LinkedIn": 0.55,
                "Threads": 0.45,
                "Facebook": 0.70,
                "Pinterest": 0.40,
            }.get(platform, 1.0)

            cur_followers = int(random.uniform(p_low, p_high) * plat_factor)
            cur_followers = max(min_followers, min(cur_followers, max_followers * 2))

            # Initial following count (inversely related to audience authority)
            if cur_followers > 100_000:
                cur_following = random.randint(120, 380)
            elif cur_followers > 30_000:
                cur_following = random.randint(280, 650)
            else:
                cur_following = random.randint(450, 1100)

            # Initial posts count
            cur_posts = random.randint(45, 280)

            # Track momentum for realistic multi-day streaks
            momentum = 1.0

            for d_idx in range(days):
                cur_date = (start_dt + timedelta(days=d_idx)).strftime("%Y-%m-%d")
                weekday = (start_dt + timedelta(days=d_idx)).weekday()  # 5, 6 is weekend

                # Record snapshot for today
                records.append({
                    "date": cur_date,
                    "creator": c_name,
                    "platform": platform,
                    "username": handle,
                    "followers": int(cur_followers),
                    "following": int(cur_following),
                    "posts": int(cur_posts),
                })

                # Simulate daily change for NEXT day
                # 1. Base expected daily gain
                avg_gain = cur_followers * base_daily_growth * growth_multiplier * momentum

                # 2. Weekend boost for visual platforms, weekday boost for LinkedIn/Twitter
                if platform in ["Instagram", "TikTok", "YouTube"] and weekday in [4, 5, 6]:
                    day_factor = random.uniform(1.15, 1.35)
                elif platform in ["LinkedIn", "Twitter"] and weekday in [1, 2, 3]:
                    day_factor = random.uniform(1.10, 1.30)
                else:
                    day_factor = random.uniform(0.85, 1.10)

                # 3. Viral Surge Event (Post blew up!)
                is_surge = random.random() < surge_prob
                is_churn = random.random() < churn_prob and not is_surge

                if is_surge:
                    # Massive spike
                    surge_gain = int(avg_gain * random.uniform(surge_multiplier * 0.7, surge_multiplier * 1.4))
                    net_daily_gain = max(150, surge_gain)
                    cur_posts += random.choice([1, 2])  # viral content was posted
                    momentum = random.uniform(1.3, 1.8)  # post-viral halo momentum
                elif is_churn:
                    # Slight follower dip (bot cleanup, unsubscribe wave)
                    churn_loss = random.randint(15, max(30, int(cur_followers * 0.0008)))
                    net_daily_gain = -churn_loss
                    momentum = max(0.6, momentum * 0.9)
                else:
                    # Normal organic daily progression
                    daily_noise = random.uniform(0.65, 1.45)
                    net_daily_gain = int(avg_gain * day_factor * daily_noise)
                    # Natural momentum decay back toward 1.0
                    momentum = momentum * 0.92 + 0.08 * 1.0

                    # Natural posting cadence
                    if random.random() < post_frequency:
                        cur_posts += 1

                # Apply follower gain
                cur_followers = max(500, cur_followers + net_daily_gain)

                # Slow, realistic following drift (sometimes follow 1 new account)
                if random.random() < 0.20:
                    cur_following += random.choice([0, 1, 1, -1])
                    cur_following = max(10, cur_following)

    df = pd.DataFrame(records)
    # Ensure correct chronological ordering
    df = df.sort_values(by=["creator", "platform", "date"]).reset_index(drop=True)
    return df


def save_to_csv(df, output_path):
    """Save dataframe to CSV, creating directories if needed."""
    os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)
    df.to_csv(output_path, index=False)
    return len(df)


def seed_to_database(df, clear_first=False):
    """Directly insert generated dataset into the SQLite database."""
    try:
        from database import create_tables, clear_all_data, import_csv_data
        create_tables()
        if clear_first:
            clear_all_data()
        count = import_csv_data(df)
        return count
    except Exception as e:
        print(f"Warning: Could not seed database directly: {e}", file=sys.stderr)
        return 0


def build_arg_parser():
    """Build command-line argument parser."""
    parser = argparse.ArgumentParser(
        description="Synthetic Social Media Follower Analytics Data Generator.",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter
    )

    parser.add_argument(
        "-c", "--creators",
        nargs="+",
        help="List of creator names (e.g. --creators Alice Bob Charlie Diana Evan)"
    )
    parser.add_argument(
        "-n", "--num-creators",
        type=int,
        default=6,
        help="Number of default creators to include (1-8)"
    )
    parser.add_argument(
        "-p", "--platforms",
        nargs="+",
        help="List of platforms (e.g. --platforms Instagram Twitter YouTube TikTok LinkedIn Threads)"
    )
    parser.add_argument(
        "-s", "--start-date",
        type=str,
        default="2023-08-01",
        help="Simulation start date (YYYY-MM-DD)"
    )
    parser.add_argument(
        "-d", "--days",
        type=int,
        default=92,
        help="Number of consecutive days to simulate"
    )
    parser.add_argument(
        "-e", "--end-date",
        type=str,
        help="Optional simulation end date (YYYY-MM-DD), overrides --days"
    )
    parser.add_argument(
        "-o", "--output",
        type=str,
        default=os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "sample_data.csv"),
        help="Output CSV file path"
    )
    parser.add_argument(
        "--min-followers",
        type=int,
        default=4_000,
        help="Minimum baseline followers"
    )
    parser.add_argument(
        "--max-followers",
        type=int,
        default=350_000,
        help="Maximum baseline followers"
    )
    parser.add_argument(
        "--growth-rate",
        type=float,
        default=0.0025,
        help="Average base daily follower growth rate (0.0025 = 0.25%%)"
    )
    parser.add_argument(
        "--surge-prob",
        type=float,
        default=0.035,
        help="Probability of viral spike day per account (0.0 to 1.0)"
    )
    parser.add_argument(
        "--surge-mult",
        type=float,
        default=12.0,
        help="Viral spike follower multiplier"
    )
    parser.add_argument(
        "--churn-prob",
        type=float,
        default=0.05,
        help="Probability of negative churn day per account (0.0 to 1.0)"
    )
    parser.add_argument(
        "--seed",
        type=int,
        default=42,
        help="Random number generator seed for reproducible datasets"
    )
    parser.add_argument(
        "--to-db",
        action="store_true",
        help="Immediately write generated records into followers_data.db"
    )
    parser.add_argument(
        "--clear-db",
        action="store_true",
        help="Clear existing records in followers_data.db before seeding"
    )
    parser.add_argument(
        "--quiet",
        action="store_true",
        help="Suppress summary statistics in terminal output"
    )

    return parser


def main():
    parser = build_arg_parser()
    args = parser.parse_args()

    # Calculate days if end-date is specified
    days = args.days
    if args.end_date:
        start_dt = datetime.strptime(args.start_date, "%Y-%m-%d")
        end_dt = datetime.strptime(args.end_date, "%Y-%m-%d")
        days = max(1, (end_dt - start_dt).days + 1)

    if not args.quiet:
        print("=" * 65)
        print("🚀 FollowerScope Synthetic Dataset Generator")
        print("=" * 65)
        print(f"  • Start Date:       {args.start_date}")
        print(f"  • Days Span:        {days} days")
        print(f"  • Surge Prob:       {args.surge_prob:.1%}")
        print(f"  • Random Seed:      {args.seed}")
        print(f"  • Target Output:    {args.output}")

    # Generate DataFrame
    df = generate_dataset(
        creators=args.creators,
        num_creators=args.num_creators if not args.creators else None,
        platforms=args.platforms,
        start_date=args.start_date,
        days=days,
        min_followers=args.min_followers,
        max_followers=args.max_followers,
        base_daily_growth=args.growth_rate,
        surge_prob=args.surge_prob,
        surge_multiplier=args.surge_mult,
        churn_prob=args.churn_prob,
        seed=args.seed
    )

    # Save to CSV
    row_count = save_to_csv(df, args.output)

    if not args.quiet:
        creators_list = sorted(df['creator'].unique().tolist())
        platforms_list = sorted(df['platform'].unique().tolist())
        total_accounts = df.groupby(['creator', 'platform']).ngroups
        min_date = df['date'].min()
        max_date = df['date'].max()

        print("-" * 65)
        print(f"✅ Generated {row_count:,} snapshot rows across:")
        print(f"   👤 {len(creators_list)} Creators: {', '.join(creators_list)}")
        print(f"   🌐 {len(platforms_list)} Platforms: {', '.join(platforms_list)}")
        print(f"   📱 {total_accounts} Monitored Accounts")
        print(f"   📅 Date Range: {min_date} to {max_date}")
        print(f"   💾 Saved to: {args.output}")

    # Optional database seeding
    if args.to_db:
        if not args.quiet:
            print("-" * 65)
            print("📦 Seeding records into SQLite database followers_data.db...")
        imported = seed_to_database(df, clear_first=args.clear_db)
        if not args.quiet:
            print(f"✨ Successfully seeded {imported:,} snapshots into database!")

    if not args.quiet:
        print("=" * 65)


if __name__ == "__main__":
    main()