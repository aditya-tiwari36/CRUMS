import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import db_manager
import sqlite3

def verify_db():
    db_manager.init_db()
    conn = db_manager.get_connection()
    c = conn.cursor()
    c.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='sensor_readings'")
    table_exists = c.fetchone()
    if table_exists:
        print("SUCCESS: sensor_readings table exists.")
    else:
        print("FAILURE: sensor_readings table missing.")
    conn.close()

if __name__ == "__main__":
    verify_db()
