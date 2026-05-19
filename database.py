import sqlite3
import json
import os

DB_FILE = "trading_bot.db"

def get_db_connection():
    conn = sqlite3.connect(DB_FILE)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Create Users Table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT UNIQUE NOT NULL,
        password_hash TEXT NOT NULL,
        role TEXT NOT NULL CHECK(role IN ('admin', 'user'))
    )
    """)
    
    # Create Patterns Table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS patterns (
        name TEXT PRIMARY KEY,
        pattern_data TEXT NOT NULL,
        signal TEXT NOT NULL CHECK(signal IN ('BUY', 'SELL'))
    )
    """)
    
    # Create Trade Logs Table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS trade_logs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
        symbol TEXT NOT NULL,
        price REAL NOT NULL,
        matched_pattern TEXT,
        action TEXT NOT NULL CHECK(action IN ('BUY', 'SELL', 'NONE')),
        status TEXT NOT NULL CHECK(status IN ('MOCK', 'LIVE'))
    )
    """)
    
    conn.commit()
    
    # Pre-populate default patterns if empty
    cursor.execute("SELECT COUNT(*) FROM patterns")
    if cursor.fetchone()[0] == 0:
        default_patterns = [
            ("V Recovery", "1.0,0.6,0.0,0.5,1.0", "BUY"),
            ("Bull Dip", "0.8,0.5,0.3,0.6,1.0", "BUY"),
            ("Steady Rise", "0.0,0.25,0.5,0.75,1.0", "BUY"),
            ("Bear Peak", "0.0,0.5,1.0,0.5,0.0", "SELL"),
            ("Steady Fall", "1.0,0.75,0.5,0.25,0.0", "SELL"),
            ("Cliff Drop", "0.5,0.8,1.0,0.3,0.0", "SELL")
        ]
        cursor.executemany("INSERT INTO patterns (name, pattern_data, signal) VALUES (?, ?, ?)", default_patterns)
        conn.commit()
        print("[Database] Pre-populated default patterns.")
        
    conn.close()

# Users Helpers
def create_user(username, password_hash, role):
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute(
            "INSERT INTO users (username, password_hash, role) VALUES (?, ?, ?)",
            (username, password_hash, role)
        )
        conn.commit()
        return True
    except sqlite3.IntegrityError:
        return False
    finally:
        conn.close()

def get_user_by_username(username):
    conn = get_db_connection()
    cursor = conn.cursor()
    user = cursor.execute("SELECT * FROM users WHERE username = ?", (username,)).fetchone()
    conn.close()
    if user:
        return dict(user)
    return None

# Patterns Helpers
def get_all_patterns():
    conn = get_db_connection()
    cursor = conn.cursor()
    rows = cursor.execute("SELECT * FROM patterns").fetchall()
    conn.close()
    
    patterns = []
    for r in rows:
        patterns.append({
            "name": r["name"],
            "pattern_data": [float(x) for x in r["pattern_data"].split(",")],
            "signal": r["signal"]
        })
    return patterns

def add_pattern(name, pattern_list, signal):
    pattern_str = ",".join(str(float(x)) for x in pattern_list)
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute(
            "INSERT OR REPLACE INTO patterns (name, pattern_data, signal) VALUES (?, ?, ?)",
            (name, pattern_str, signal)
        )
        conn.commit()
        return True
    except Exception as e:
        print(f"[Database Error] Failed to add pattern: {e}")
        return False
    finally:
        conn.close()

def delete_pattern(name):
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("DELETE FROM patterns WHERE name = ?", (name,))
        conn.commit()
        return True
    except Exception as e:
        print(f"[Database Error] Failed to delete pattern: {e}")
        return False
    finally:
        conn.close()

# Logs Helpers
def log_trade(symbol, price, matched_pattern, action, status):
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute(
            "INSERT INTO trade_logs (symbol, price, matched_pattern, action, status) VALUES (?, ?, ?, ?, ?)",
            (symbol, price, matched_pattern, action, status)
        )
        conn.commit()
        return True
    except Exception as e:
        print(f"[Database Error] Failed to log trade: {e}")
        return False
    finally:
        conn.close()

def get_trade_logs(limit=100):
    conn = get_db_connection()
    cursor = conn.cursor()
    rows = cursor.execute("SELECT * FROM trade_logs ORDER BY timestamp DESC LIMIT ?", (limit,)).fetchall()
    conn.close()
    return [dict(r) for r in rows]

# Initialize on import
init_db()
