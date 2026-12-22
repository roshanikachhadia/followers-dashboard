import sqlite3
import pandas as pd
import os

DB_NAME = os.path.join(os.path.dirname(os.path.abspath(__file__)), "followers_data.db")

def get_connection():
    """Establish and return SQLite connection."""
    conn = sqlite3.connect(DB_NAME, timeout=15, check_same_thread=False)
    return conn

def create_tables():
    """Initialize database tables and run automatic migrations if needed."""
    conn = get_connection()
    cursor = conn.cursor()
    
    # 1. Creators Table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS creators (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL UNIQUE
        )
    ''')
    
    # 2. Accounts Table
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
    
    # 3. Follower Snapshots Table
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

    # Schema migration: Check if following and posts columns exist in follower_snapshots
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

    # Ensure unique index exists on (account_id, date) for ON CONFLICT upsert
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
    except Exception:
        pass
            
    conn.close()

# --- CREATOR FUNCTIONS ---

def add_creator(name):
    """Add a new creator to the database."""
    name = (name or "").strip()
    if not name:
        return False
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute("INSERT INTO creators (name) VALUES (?)", (name,))
        conn.commit()
        return True
    except sqlite3.IntegrityError:
        return False
    finally:
        conn.close()

def get_all_creators():
    """Retrieve all creator names sorted alphabetically."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT name FROM creators ORDER BY name")
    creators = [row[0] for row in cursor.fetchall()]
    conn.close()
    return creators

def delete_creator(name):
    """Delete a creator and their associated accounts and snapshots."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT id FROM creators WHERE name = ?", (name,))
    creator = cursor.fetchone()
    if not creator:
        conn.close()
        return False
    creator_id = creator[0]
    
    # Delete snapshots
    cursor.execute('''
        DELETE FROM follower_snapshots 
        WHERE account_id IN (SELECT id FROM accounts WHERE creator_id = ?)
    ''', (creator_id,))
    # Delete accounts
    cursor.execute("DELETE FROM accounts WHERE creator_id = ?", (creator_id,))
    # Delete creator
    cursor.execute("DELETE FROM creators WHERE id = ?", (creator_id,))
    
    conn.commit()
    conn.close()
    return True

# --- ACCOUNT FUNCTIONS ---

def add_account(creator_name, platform, username):
    """Add an account for a given creator."""
    try:
        conn = get_connection()
        cursor = conn.cursor()
        
        cursor.execute("SELECT id FROM creators WHERE name = ?", (creator_name,))
        creator = cursor.fetchone()
        if not creator:
            conn.close()
            return False 
        creator_id = creator[0]
        
        cursor.execute(
            "SELECT id FROM accounts WHERE creator_id = ? AND platform = ? AND username = ?", 
            (creator_id, platform, username)
        )
        if cursor.fetchone():
            conn.close()
            return "duplicate"
            
        cursor.execute(
            "INSERT INTO accounts (creator_id, platform, username) VALUES (?, ?, ?)", 
            (creator_id, platform, username)
        )
        conn.commit()
        conn.close()
        return True
    except Exception as e:
        print("Error adding account:", e)
        return False

def get_all_accounts():
    """Retrieve all accounts with creator name."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('''
        SELECT accounts.id, creators.name, accounts.platform, accounts.username
        FROM accounts 
        JOIN creators ON accounts.creator_id = creators.id
        ORDER BY creators.name, accounts.platform
    ''')
    accounts = cursor.fetchall()
    conn.close()
    return accounts

def delete_account(account_id):
    """Delete an account and its snapshots."""
    try:
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("DELETE FROM follower_snapshots WHERE account_id = ?", (account_id,))
        cursor.execute("DELETE FROM accounts WHERE id = ?", (account_id,))
        conn.commit()
        conn.close()
        return True
    except Exception as e:
        print("Error deleting account:", e)
        return False

# --- SNAPSHOT FUNCTIONS ---

def add_snapshot(account_id, date, followers, following=0, posts=0):
    """Insert or update a follower snapshot."""
    try:
        conn = get_connection()
        cursor = conn.cursor()
        # Insert or replace to avoid duplicates on the same date
        cursor.execute('''
            INSERT INTO follower_snapshots (account_id, date, followers, following, posts)
            VALUES (?, ?, ?, ?, ?)
            ON CONFLICT(account_id, date) DO UPDATE SET
                followers=excluded.followers,
                following=excluded.following,
                posts=excluded.posts
        ''', (account_id, date, int(followers), int(following), int(posts)))
        conn.commit()
        conn.close()
        return True
    except Exception as e:
        print("Error adding snapshot:", e)
        return False

def delete_snapshot(snapshot_id):
    """Delete a specific snapshot by its ID."""
    try:
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("DELETE FROM follower_snapshots WHERE id = ?", (snapshot_id,))
        conn.commit()
        conn.close()
        return True
    except Exception as e:
        print("Error deleting snapshot:", e)
        return False

# --- DATA RETRIEVAL & IMPORT ---

def load_data_from_db():
    """Load all snapshot records as a pandas DataFrame."""
    conn = get_connection()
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
    df = pd.read_sql_query(query, conn)
    conn.close()
    return df

def import_csv_data(df):
    """Bulk import records from a dataframe into the database."""
    create_tables()
    conn = get_connection()
    cursor = conn.cursor()
    imported_count = 0

    has_following = 'following' in df.columns
    has_posts = 'posts' in df.columns

    for _, row in df.iterrows():
        if pd.isna(row['creator']) or pd.isna(row['platform']) or pd.isna(row['username']) or pd.isna(row['date']):
            continue
        creator_name = str(row['creator']).strip()
        platform = str(row['platform']).strip()
        username = str(row['username']).strip()
        date = str(row['date']).strip()
        if not creator_name or not platform or not username or not date:
            continue
        try:
            followers = int(float(row['followers']))
        except (ValueError, TypeError):
            continue

        try:
            following = int(float(row['following'])) if has_following and pd.notna(row['following']) else 0
        except (ValueError, TypeError):
            following = 0
        try:
            posts = int(float(row['posts'])) if has_posts and pd.notna(row['posts']) else 0
        except (ValueError, TypeError):
            posts = 0

        # 1. Ensure creator
        cursor.execute("INSERT OR IGNORE INTO creators (name) VALUES (?)", (creator_name,))
        cursor.execute("SELECT id FROM creators WHERE name = ?", (creator_name,))
        creator_row = cursor.fetchone()
        if not creator_row:
            continue
        creator_id = creator_row[0]

        # 2. Ensure account
        cursor.execute(
            "INSERT OR IGNORE INTO accounts (creator_id, platform, username) VALUES (?, ?, ?)", 
            (creator_id, platform, username)
        )
        cursor.execute(
            "SELECT id FROM accounts WHERE creator_id = ? AND platform = ? AND username = ?", 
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
    conn.close()
    return imported_count

def seed_sample_data(clear_first=False):
    """Load default sample dataset if available, or generate if missing."""
    sample_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "sample_data.csv")
    if os.path.exists(sample_path) and os.path.getsize(sample_path) > 100:
        df = pd.read_csv(sample_path)
    else:
        from generate_data import generate_dataset, save_to_csv
        df = generate_dataset()
        save_to_csv(df, sample_path)

    if clear_first:
        clear_all_data()
    return import_csv_data(df)

def generate_and_seed_data(**kwargs):
    """Generate custom synthetic dataset and seed into database."""
    from generate_data import generate_dataset
    clear_first = kwargs.pop('clear_first', True)
    df = generate_dataset(**kwargs)
    if clear_first:
        clear_all_data()
    count = import_csv_data(df)
    return count, df

def clear_all_data():
    """Clear all records from database (fresh start)."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM follower_snapshots")
    cursor.execute("DELETE FROM accounts")
    cursor.execute("DELETE FROM creators")
    conn.commit()
    conn.close()
    return True