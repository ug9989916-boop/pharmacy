import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent / "pharmacy.db"

def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn

def init_db():
    with get_db() as db:
        db.executescript("""
        CREATE TABLE IF NOT EXISTS users(
          id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL,
          email TEXT UNIQUE NOT NULL, password_hash TEXT NOT NULL,
          role TEXT NOT NULL DEFAULT 'customer', created_at TEXT DEFAULT CURRENT_TIMESTAMP
        );
        CREATE TABLE IF NOT EXISTS medicines(
          id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL,
          category TEXT NOT NULL DEFAULT 'Other', description TEXT DEFAULT '',
          price REAL NOT NULL CHECK(price >= 0), stock INTEGER NOT NULL DEFAULT 0 CHECK(stock >= 0),
          expiry_date TEXT, created_at TEXT DEFAULT CURRENT_TIMESTAMP
        );
        CREATE TABLE IF NOT EXISTS orders(
          id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER NOT NULL,
          total REAL NOT NULL, status TEXT NOT NULL DEFAULT 'pending',
          created_at TEXT DEFAULT CURRENT_TIMESTAMP,
          FOREIGN KEY(user_id) REFERENCES users(id)
        );
        CREATE TABLE IF NOT EXISTS order_items(
          id INTEGER PRIMARY KEY AUTOINCREMENT, order_id INTEGER NOT NULL,
          medicine_id INTEGER NOT NULL, medicine_name TEXT NOT NULL,
          quantity INTEGER NOT NULL, unit_price REAL NOT NULL,
          FOREIGN KEY(order_id) REFERENCES orders(id),
          FOREIGN KEY(medicine_id) REFERENCES medicines(id)
        );
        CREATE TABLE IF NOT EXISTS tokens(
          token_hash TEXT PRIMARY KEY, user_id INTEGER NOT NULL,
          FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE
        );
        """)
        count = db.execute("SELECT COUNT(*) FROM medicines").fetchone()[0]
        if count == 0:
            db.executemany("INSERT INTO medicines(name,category,description,price,stock) VALUES(?,?,?,?,?)", [
              ("Paracetamol 500mg","Pain Relief","Common pain and fever relief. Use as directed.",25,100),
              ("Vitamin C","Vitamins","Vitamin supplement.",80,45),
              ("Antiseptic Cream","First Aid","For minor skin care; follow label instructions.",65,30),
              ("Hand Sanitizer","Personal Care","Hand hygiene product.",50,60)
            ])
