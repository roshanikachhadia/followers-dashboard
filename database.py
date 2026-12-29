import sqlite3
import functools
import logging
import pandas as pd
import os

DB_NAME = os.path.join(os.path.dirname(os.path.abspath(__file__)), "followers_data.db")
MAX_COUNT = 1_000_000_000_000  # 1 trillion — prevents SQLite 64-bit INTEGER overflow
MAX_NAME_LEN = 100


def _clean_text(value):
    """Strip surrounding whitespace and collapse control characters (newlines/tabs)."""
    if value is None or pd.isna(value):
        return ""
    return " ".join(str(value).split())


def _parse_clean_int(value, allow_none=False):
    """Parse a count safely (strips commas/spaces, rejects NaN/inf/negative/>MAX_COUNT)."""
    if value is None or pd.isna(value):
        return None if allow_none else 0
    s = str(value).replace(",", "").strip()
    if not s or s.lower() == "nan":
        return None if allow_none else 0
    f = float(s)
    if not (f == f) or f == float("inf") or f == float("-inf"):
        raise ValueError("Value must be a finite number.")
    if f < 0 or f > MAX_COUNT:
        raise ValueError(f"Value must be between 0 and {MAX_COUNT:,}.")
    return int(round(f))

logger = logging.getLogger(__name__)


class UserFacingError(Exception):
    """An expected problem described in plain language — safe to show in the UI."""


def _friendly(action, exc):
    """Log the full traceback for debugging, then describe the failure in plain words."""
    logger.error("FollowerScope: %s", action, exc_info=True)
    detail = str(exc).lower()
    if "locked" in detail or "busy" in detail:
        return (
            f"{action} failed: the database is busy — another browser tab, a running import, "
            "or another program is using followers_data.db. Wait a few seconds and try again."
        )
    if "readonly" in detail or "unable to open" in detail or "permission" in detail:
        return (
            f"{action} failed: followers_data.db cannot be opened for writing. "
            "Check that the file and its folder are not read-only, then refresh the page."
        )
    if "malformed" in detail or "not a database" in detail:
        return (
            f"{action} failed: followers_data.db looks corrupted or is not a FollowerScope database. "
            "Restore it from a backup, or move the file aside and reload to start fresh."
        )
    return f"{action} failed ({type(exc).__name__}). Refresh the page and try again."


def _guard(action):
    """Run a database function, turning sqlite3 errors into UserFacingError messages."""
    def decorator(func):
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            try:
                return func(*args, **kwargs)
            except UserFacingError:
                raise
            except sqlite3.Error as exc:
                raise UserFacingError(_friendly(action, exc)) from exc
        return wrapper
    return decorator


@_guard("Opening the local database")
def get_connection():
    """Establish and return SQLite connection."""
    # Streamlit reruns can touch SQLite from different worker threads; timeout cushions brief write locks.
    conn = sqlite3.connect(DB_NAME, timeout=15, check_same_thread=False)
    return conn

@_guard("Preparing the local database")
def create_tables():
    """Initialize database tables and run automatic migrations if needed."""
    conn = get_connection()
    try:
        cursor = conn.cursor()
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS creators (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL UNIQUE
            )
        ''')
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS accounts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                creator_id INTEGER,
                platform TEXT NOT NULL,
                username TEXT NOT NULL,
                FOREIGN KEY (creator_id) REFERENCES creators(id) ON DELETE CASCADE,
                UNIQUE(creator_id, platform, username)
            )
        ''')
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS follower_snapshots (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                account_id INTEGER,
                date TEXT NOT NULL,
                followers INTEGER NOT NULL,
                following INTEGER DEFAULT 0,
                posts INTEGER DEFAULT 0,
                FOREIGN KEY (account_id) REFERENCES accounts(id) ON DELETE CASCADE,
                UNIQUE(account_id, date)
            )
        ''')
        conn.commit()

        # Backfill columns added after the initial schema shipped.
        cursor.execute("PRAGMA table_info(follower_snapshots)")
        existing_cols = [row[1] for row in cursor.fetchall()]
        
        if "following" not in existing_cols:
            try:
                cursor.execute("ALTER TABLE follower_snapshots ADD COLUMN following INTEGER DEFAULT 0")
                conn.commit()
            except sqlite3.OperationalError:
                pass

        if "posts" not in existing_cols:
            try:
                cursor.execute("ALTER TABLE follower_snapshots ADD COLUMN posts INTEGER DEFAULT 0")
                conn.commit()
            except sqlite3.OperationalError:
                pass

        # Legacy DBs lack UNIQUE(account_id, date), which ON CONFLICT upserts require; deduplicate before indexing.
        try:
            cursor.execute('''
                DELETE FROM follower_snapshots 
                WHERE id NOT IN (
                    SELECT MAX(id) FROM follower_snapshots GROUP BY account_id, date
                )
            ''')
            cursor.execute('''
                CREATE UNIQUE INDEX IF NOT EXISTS idx_snapshots_account_date 
                ON follower_snapshots(account_id, date)
            ''')
            cursor.execute('''
                CREATE UNIQUE INDEX IF NOT EXISTS idx_accounts_creator_platform_user 
                ON accounts(creator_id, platform, username)
            ''')
            conn.commit()
        except sqlite3.Error:
            logger.warning("FollowerScope: could not ensure unique indexes during migration", exc_info=True)
    finally:
        conn.close()

# --- CREATOR FUNCTIONS ---

@_guard("Saving the creator")
def add_creator(name):
    """Add a new creator to the database (case-insensitive duplicate check)."""
    name = _clean_text(name)
    if not name or len(name) > MAX_NAME_LEN:
        return False
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT id FROM creators WHERE LOWER(name) = LOWER(?)", (name,))
        if cursor.fetchone():
            return False
        cursor.execute("INSERT INTO creators (name) VALUES (?)", (name,))
        conn.commit()
        return True
    except sqlite3.IntegrityError:
        return False
    finally:
        conn.close()

@_guard("Loading the list of creators")
def get_all_creators():
    """Retrieve all creator names sorted alphabetically."""
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT name FROM creators ORDER BY name")
        return [row[0] for row in cursor.fetchall()]
    finally:
        conn.close()

@_guard("Deleting the creator")
def delete_creator(name):
    """Delete a creator and their associated accounts and snapshots (case-insensitive)."""
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT id FROM creators WHERE LOWER(name) = LOWER(?)", (_clean_text(name),))
        creator = cursor.fetchone()
        if not creator:
            return False
        creator_id = creator[0]
        
        # Delete children explicitly because SQLite disables ON DELETE CASCADE unless PRAGMA foreign_keys = ON.
        cursor.execute('''
            DELETE FROM follower_snapshots 
            WHERE account_id IN (SELECT id FROM accounts WHERE creator_id = ?)
        ''', (creator_id,))
        cursor.execute("DELETE FROM accounts WHERE creator_id = ?", (creator_id,))
        cursor.execute("DELETE FROM creators WHERE id = ?", (creator_id,))
        
        conn.commit()
        return True
    finally:
        conn.close()

# --- ACCOUNT FUNCTIONS ---

@_guard("Saving the social account")
def add_account(creator_name, platform, username):
    """Add an account for a given creator (strips leading @, case-insensitive duplicate check)."""
    platform = _clean_text(platform)
    username = _clean_text(username).lstrip("@").strip()
    if not platform or not username or len(platform) > MAX_NAME_LEN or len(username) > MAX_NAME_LEN:
        return False
    conn = get_connection()
    try:
        cursor = conn.cursor()
        
        cursor.execute("SELECT id FROM creators WHERE LOWER(name) = LOWER(?)", ((creator_name or "").strip(),))
        creator = cursor.fetchone()
        if not creator:
            return False 
        creator_id = creator[0]
        
        cursor.execute(
            "SELECT id FROM accounts WHERE creator_id = ? AND LOWER(platform) = LOWER(?) AND LOWER(username) = LOWER(?)", 
            (creator_id, platform, username)
        )
        if cursor.fetchone():
            return "duplicate"
            
        cursor.execute(
            "INSERT INTO accounts (creator_id, platform, username) VALUES (?, ?, ?)", 
            (creator_id, platform, username)
        )
        conn.commit()
        return True
    finally:
        conn.close()

@_guard("Loading the list of accounts")
def get_all_accounts():
    """Retrieve all accounts with creator name."""
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute('''
            SELECT accounts.id, creators.name, accounts.platform, accounts.username
            FROM accounts 
            JOIN creators ON accounts.creator_id = creators.id
            ORDER BY creators.name, accounts.platform
        ''')
        return cursor.fetchall()
    finally:
        conn.close()

@_guard("Deleting the account")
def delete_account(account_id):
    """Delete an account and its snapshots."""
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute("DELETE FROM follower_snapshots WHERE account_id = ?", (account_id,))
        cursor.execute("DELETE FROM accounts WHERE id = ?", (account_id,))
        conn.commit()
        return True
    finally:
        conn.close()

# --- SNAPSHOT FUNCTIONS ---

@_guard("Saving the snapshot")
def add_snapshot(account_id, date, followers, following=0, posts=0):
    """Insert or update a follower snapshot (validates finite non-negative counts)."""
    try:
        followers_i = _parse_clean_int(followers)
        following_i = _parse_clean_int(following)
        posts_i = _parse_clean_int(posts)
    except (TypeError, ValueError) as exc:
        raise UserFacingError(
            f"Follower, following and post counts must be whole numbers between 0 and {MAX_COUNT:,} "
            "(for example 48250 — no negative values, infinity, letters, or blanks)."
        ) from exc

    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute('''
            INSERT INTO follower_snapshots (account_id, date, followers, following, posts)
            VALUES (?, ?, ?, ?, ?)
            ON CONFLICT(account_id, date) DO UPDATE SET
                followers=excluded.followers,
                following=excluded.following,
                posts=excluded.posts
        ''', (account_id, date, followers_i, following_i, posts_i))
        conn.commit()
        return True
    finally:
        conn.close()

@_guard("Deleting the snapshot")
def delete_snapshot(snapshot_id):
    """Delete a specific snapshot by its ID."""
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute("DELETE FROM follower_snapshots WHERE id = ?", (snapshot_id,))
        conn.commit()
        return True
    finally:
        conn.close()

# --- DATA RETRIEVAL & IMPORT ---

@_guard("Loading snapshots from the database")
def load_data_from_db():
    """Load all snapshot records as a pandas DataFrame."""
    conn = get_connection()
    try:
        query = '''
            SELECT 
                follower_snapshots.id AS snapshot_id,
                creators.name AS creator, 
                accounts.platform AS platform, 
                accounts.username AS username, 
                follower_snapshots.date AS date, 
                follower_snapshots.followers AS followers,
                COALESCE(follower_snapshots.following, 0) AS following,
                COALESCE(follower_snapshots.posts, 0) AS posts
            FROM follower_snapshots
            JOIN accounts ON follower_snapshots.account_id = accounts.id
            JOIN creators ON accounts.creator_id = creators.id
            ORDER BY follower_snapshots.date ASC
        '''
        return pd.read_sql_query(query, conn)
    finally:
        conn.close()

@_guard("Importing records")
def import_csv_data(df):
    """Bulk import records from a dataframe into the database."""
    missing = [c for c in ('creator', 'platform', 'username', 'date', 'followers') if c not in df.columns]
    if missing:
        raise UserFacingError(
            f"The data is missing required column(s): {', '.join(missing)}. "
            "Expected headers: creator, platform, username, date, followers "
            "(optional: following, posts)."
        )

    create_tables()
    conn = get_connection()
    try:
        cursor = conn.cursor()
        imported_count = 0

        has_following = 'following' in df.columns
        has_posts = 'posts' in df.columns

        for _, row in df.iterrows():
            if pd.isna(row['creator']) or pd.isna(row['platform']) or pd.isna(row['username']) or pd.isna(row['date']):
                continue
            creator_name = _clean_text(row['creator'])[:MAX_NAME_LEN]
            platform = _clean_text(row['platform'])[:MAX_NAME_LEN]
            username = _clean_text(row['username']).lstrip("@").strip()[:MAX_NAME_LEN]
            date = _clean_text(row['date'])
            if not creator_name or not platform or not username or not date:
                continue
            try:
                followers = _parse_clean_int(row['followers'], allow_none=True)
                if followers is None:
                    continue
            except (ValueError, TypeError):
                continue

            try:
                following = _parse_clean_int(row['following']) if has_following else 0
            except (ValueError, TypeError):
                following = 0
            try:
                posts = _parse_clean_int(row['posts']) if has_posts else 0
            except (ValueError, TypeError):
                posts = 0

            # 1. Ensure creator (case-insensitive reuse of existing creator)
            cursor.execute("SELECT id FROM creators WHERE LOWER(name) = LOWER(?)", (creator_name,))
            creator_row = cursor.fetchone()
            if not creator_row:
                cursor.execute("INSERT OR IGNORE INTO creators (name) VALUES (?)", (creator_name,))
                cursor.execute("SELECT id FROM creators WHERE LOWER(name) = LOWER(?)", (creator_name,))
                creator_row = cursor.fetchone()
            if not creator_row:
                continue
            creator_id = creator_row[0]

            # 2. Ensure account (case-insensitive reuse of existing account)
            cursor.execute(
                "SELECT id FROM accounts WHERE creator_id = ? AND LOWER(platform) = LOWER(?) AND LOWER(username) = LOWER(?)", 
                (creator_id, platform, username)
            )
            account_row = cursor.fetchone()
            if not account_row:
                cursor.execute(
                    "INSERT OR IGNORE INTO accounts (creator_id, platform, username) VALUES (?, ?, ?)", 
                    (creator_id, platform, username)
                )
                cursor.execute(
                    "SELECT id FROM accounts WHERE creator_id = ? AND LOWER(platform) = LOWER(?) AND LOWER(username) = LOWER(?)", 
                    (creator_id, platform, username)
                )
                account_row = cursor.fetchone()
            if not account_row:
                continue
            account_id = account_row[0]

            # 3. Insert or update snapshot
            cursor.execute('''
                INSERT INTO follower_snapshots (account_id, date, followers, following, posts)
                VALUES (?, ?, ?, ?, ?)
                ON CONFLICT(account_id, date) DO UPDATE SET
                    followers=excluded.followers,
                    following=excluded.following,
                    posts=excluded.posts
            ''', (account_id, date, followers, following, posts))
            imported_count += 1

        conn.commit()
        return imported_count
    finally:
        conn.close()

@_guard("Seeding the demo dataset")
def seed_sample_data(clear_first=False):
    """Load default sample dataset if available, or generate if missing."""
    sample_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "sample_data.csv")
    if os.path.exists(sample_path) and os.path.getsize(sample_path) > 100:
        try:
            df = pd.read_csv(sample_path)
        except Exception as exc:
            logger.error("FollowerScope: could not read %s", sample_path, exc_info=True)
            raise UserFacingError(
                f"Couldn't read data/sample_data.csv ({type(exc).__name__}). "
                "The file may be corrupted or saved with unusual encoding — re-export it as UTF-8 CSV, "
                "or delete it and use Generate & Seed to recreate it."
            ) from exc
    else:
        from generate_data import generate_dataset, save_to_csv
        df = generate_dataset()
        save_to_csv(df, sample_path)

    required_cols = {'creator', 'platform', 'username', 'date', 'followers'}
    if df.empty or not required_cols.issubset(df.columns):
        return 0
    if clear_first:
        clear_all_data()
    return import_csv_data(df)

@_guard("Generating and seeding a custom dataset")
def generate_and_seed_data(**kwargs):
    """Generate custom synthetic dataset and seed into database."""
    from generate_data import generate_dataset
    clear_first = kwargs.pop('clear_first', True)
    df = generate_dataset(**kwargs)
    if df.empty:
        return 0, df
    if clear_first:
        clear_all_data()
    count = import_csv_data(df)
    return count, df

@_guard("Clearing the database")
def clear_all_data():
    """Clear all records from database (fresh start)."""
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute("DELETE FROM follower_snapshots")
        cursor.execute("DELETE FROM accounts")
        cursor.execute("DELETE FROM creators")
        conn.commit()
        return True
    finally:
        conn.close()