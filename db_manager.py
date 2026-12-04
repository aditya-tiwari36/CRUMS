import sqlite3
import datetime
import os

DB_NAME = "crm.db"

def get_connection():
    """Establish and return a database connection."""
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row  # Access columns by name
    return conn

def init_db():
    """Initialize the database with required tables."""
    conn = get_connection()
    cursor = conn.cursor()
    
    # 1. rooms table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS rooms (
            room_id TEXT PRIMARY KEY,
            room_type TEXT,
            capacity INTEGER
        )
    ''')
    
    # 2. usage_logs table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS usage_logs (
            log_id INTEGER PRIMARY KEY AUTOINCREMENT,
            room_id TEXT,
            date TEXT,
            time_slot TEXT,
            subject TEXT,
            faculty TEXT,
            student_count INTEGER,
            status TEXT,
            FOREIGN KEY (room_id) REFERENCES rooms (room_id)
        )
    ''')
    
    # 3. energy_estimates table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS energy_estimates (
            room_id TEXT,
            energy_per_hour REAL,
            FOREIGN KEY (room_id) REFERENCES rooms (room_id)
        )
    ''')
    
    # 4. equipment_context table (SUPPORTING CONTEXT ONLY)
    # Equipment is NOT a resource type, just contextual data explaining rooms
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS equipment_context (
            context_id INTEGER PRIMARY KEY AUTOINCREMENT,
            room_id TEXT,
            area_name TEXT,
            equipment_type TEXT NOT NULL,
            total_quantity INTEGER,
            quantity_used INTEGER,
            date TEXT,
            time_slot TEXT,
            FOREIGN KEY (room_id) REFERENCES rooms (room_id)
        )
    ''')

    # 5. sensor_readings table (NEW for granular power monitoring)
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS sensor_readings (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            room_id TEXT,
            timestamp DATETIME,
            power_kw REAL,
            is_occupancy_detected BOOLEAN,
            FOREIGN KEY (room_id) REFERENCES rooms (room_id)
        )
    ''')
    
    conn.commit()
    conn.close()
    print("Database initialized successfully.")

def add_room(room_id, room_type, capacity, energy_per_hour=1.5):
    """Add a new room to the database."""
    conn = get_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("INSERT OR IGNORE INTO rooms (room_id, room_type, capacity) VALUES (?, ?, ?)",
                       (room_id, room_type, capacity))
        
        # Also init energy estimate
        cursor.execute("INSERT OR IGNORE INTO energy_estimates (room_id, energy_per_hour) VALUES (?, ?)",
                       (room_id, energy_per_hour))
        conn.commit()
    except sqlite3.Error as e:
        print(f"Error adding room: {e}")
    finally:
        conn.close()

def is_booked(room_id, date, time_slot):
    """Check if a room is already booked for a specific slot."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('''
        SELECT count(*) FROM usage_logs 
        WHERE room_id = ? AND date = ? AND time_slot = ? AND status = 'Used'
    ''', (room_id, date, time_slot))
    count = cursor.fetchone()[0]
    conn.close()
    return count > 0

def add_log(room_id, date, time_slot, subject, faculty, student_count, status="Used"):
    """Add a usage log entry."""
    conn = get_connection()
    cursor = conn.cursor()
    try:
        cursor.execute('''
            INSERT INTO usage_logs (room_id, date, time_slot, subject, faculty, student_count, status)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        ''', (room_id, date, time_slot, subject, faculty, student_count, status))
        conn.commit()
        return True
    except sqlite3.Error as e:
        print(f"Error logging usage: {e}")
        return False
    finally:
        conn.close()

def get_all_rooms():
    """Fetch all rooms."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM rooms")
    rooms = cursor.fetchall()
    conn.close()
    return rooms

def get_all_logs():
    """Fetch all usage logs."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM usage_logs")
    logs = cursor.fetchall()
    conn.close()
    return logs

def get_booked_slots(room_id, date):
    """Get list of booked time slots for a specific room and date."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('''
        SELECT time_slot FROM usage_logs 
        WHERE room_id = ? AND date = ? AND status = 'Used'
    ''', (room_id, date))
    slots = [row[0] for row in cursor.fetchall()]
    conn.close()
    return slots

def get_booked_details(room_id, date):
    """Get detailed booked slots (time, subject, count) for a specific room and date."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('''
        SELECT time_slot, subject, student_count FROM usage_logs 
        WHERE room_id = ? AND date = ? AND status = 'Used'
    ''', (room_id, date))
    details = [{"time": row[0], "subject": row[1], "count": row[2]} for row in cursor.fetchall()]
    conn.close()
    return details

def get_timetable_data(room_id=None, date=None):
    """Fetch timetable data, optionally filtered by room and date."""
    conn = get_connection()
    cursor = conn.cursor()
    query = "SELECT * FROM usage_logs WHERE 1=1"
    params = []
    
    if room_id and room_id != "All Rooms":
        query += " AND room_id = ?"
        params.append(room_id)
        
    if date:
        query += " AND date = ?"
        params.append(date)
        
    query += " ORDER BY date DESC, time_slot ASC"
    
    cursor.execute(query, tuple(params))
    logs = cursor.fetchall()
    conn.close()
    return logs

def cancel_booking(room_id, date, time_slot):
    """Mark a booking as Cancelled."""
    conn = get_connection()
    cursor = conn.cursor()
    try:
        cursor.execute('''
            UPDATE usage_logs 
            SET status = 'Cancelled' 
            WHERE room_id = ? AND date = ? AND time_slot = ? AND status = 'Used'
        ''', (room_id, date, time_slot))
        
        if cursor.rowcount > 0:
            conn.commit()
            return True, "Booking cancelled successfully."
        else:
            return False, "No active booking found for this slot."
            
    except sqlite3.Error as e:
        return False, f"Database error: {e}"
    finally:
        conn.close()

# ============================================================
# EQUIPMENT CONTEXT FUNCTIONS (SUPPORTING DATA ONLY)
# Equipment context is used to EXPLAIN room insights, not classify
# ============================================================

def add_equipment_context(room_id, area_name, equipment_type, total_qty, qty_used, date, time_slot):
    """Add contextual equipment data linked to a room or area."""
    conn = get_connection()
    cursor = conn.cursor()
    try:
        cursor.execute('''
            INSERT INTO equipment_context 
            (room_id, area_name, equipment_type, total_quantity, quantity_used, date, time_slot)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        ''', (room_id, area_name, equipment_type, total_qty, qty_used, date, time_slot))
        conn.commit()
        return True
    except sqlite3.Error as e:
        print(f"Error adding equipment context: {e}")
        return False
    finally:
        conn.close()

def get_equipment_context_for_room(room_id, date=None):
    """Get equipment context explaining why a room is underutilized/overutilized."""
    conn = get_connection()
    cursor = conn.cursor()
    
    query = "SELECT * FROM equipment_context WHERE room_id = ?"
    params = [room_id]
    
    if date:
        query += " AND date = ?"
        params.append(date)
    
    cursor.execute(query, params)
    context = cursor.fetchall()
    conn.close()
    return context

def get_equipment_context_for_area(area_name, date=None):
    """Get equipment context for miscellaneous areas (corridors, etc)."""
    conn = get_connection()
    cursor = conn.cursor()
    
    query = "SELECT * FROM equipment_context WHERE area_name = ?"
    params = [area_name]
    
    if date:
        query += " AND date = ?"
        params.append(date)
    
    cursor.execute(query, params)
    context = cursor.fetchall()
    conn.close()
    return context

def get_all_equipment_context(date=None):
    """Get all equipment context data."""
    conn = get_connection()
    cursor = conn.cursor()
    
    if date:
        cursor.execute("SELECT * FROM equipment_context WHERE date = ? ORDER BY date DESC", (date,))
    else:
        cursor.execute("SELECT * FROM equipment_context ORDER BY date DESC")
    
    context = cursor.fetchall()
    conn.close()
    return context


# ============================================================
# SENSOR DATA FUNCTIONS (REAL-TIME POWER)
# ============================================================

def add_sensor_reading(room_id, power_kw, timestamp=None, is_occupancy_detected=False):
    """Add a new sensor reading."""
    if timestamp is None:
        timestamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('''
        INSERT INTO sensor_readings (room_id, timestamp, power_kw, is_occupancy_detected)
        VALUES (?, ?, ?, ?)
    ''', (room_id, timestamp, power_kw, is_occupancy_detected))
    conn.commit()
    conn.close()

def get_latest_reading(room_id):
    """Get the most recent sensor reading for a room."""
    conn = get_connection()
    cursor = conn.cursor()
    # Use "now" cutoff so future-dated simulation rows don't mask current state.
    now_str = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    cursor.execute('''
        SELECT timestamp, power_kw, is_occupancy_detected 
        FROM sensor_readings 
        WHERE room_id = ? 
        AND timestamp <= ?
        ORDER BY timestamp DESC 
        LIMIT 1
    ''', (room_id, now_str))
    row = cursor.fetchone()
    conn.close()
    return row

def get_readings_window(room_id, hours=24):
    """Get readings for the last N hours."""
    conn = get_connection()
    cursor = conn.cursor()
    
    # Calculate cutoff time (simple python-side calc to be safe with string dates)
    # Ideally we'd use SQLite datetime functions but this is safer across simple setups
    # Getting ALL readings for room then filtering in python might be slow but safe for small MVP
    # OR use sqlite datetime('now', '-24 hours')
    
    cursor.execute('''
        SELECT timestamp, power_kw 
        FROM sensor_readings 
        WHERE room_id = ? 
        AND timestamp >= datetime('now', ?)
        ORDER BY timestamp ASC
    ''', (room_id, f'-{hours} hours'))
    
    rows = cursor.fetchall()
    conn.close()
    return rows

if __name__ == "__main__":
    init_db()
