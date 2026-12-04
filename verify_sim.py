import data_simulator
import db_manager
import analytics_engine
import datetime

def verify_simulation():
    print(">>> 1. Clearing Old Data...")
    db_manager.clear_simulation_data()
    
    print(">>> 2. Running Simulation (1 Day)...")
    # Simulate 1 day
    data_simulator.run_simulation(days=1)
    
    print(">>> 3. Verifying Database...")
    conn = db_manager.get_connection()
    c = conn.cursor()
    
    # Check equipment_logs
    c.execute("SELECT COUNT(*) FROM equipment_logs")
    log_count = c.fetchone()[0]
    print(f"   - Equipment Logs: {log_count} rows")
    
    # Check cache
    c.execute("SELECT COUNT(*) FROM room_power_cache")
    cache_count = c.fetchone()[0]
    print(f"   - Room Power Cache: {cache_count} rows")
    
    # Check latest timestamp
    latest = db_manager.get_latest_simulation_timestamp()
    print(f"   - Latest Timestamp: {latest}")
    
    # Check Analytics
    print(">>> 4. Verifying Analytics...")
    rooms = db_manager.get_all_rooms()
    if rooms:
        rid = rooms[0]['room_id']
        print(f"   - Analyzing Room: {rid}")
        
        summary = analytics_engine.get_room_analytics_summary(rid)
        print(f"   - Utilization: {summary['utilization_pct']}%")
        print(f"   - Health Score: {summary['health_score']}")
        print(f"   - Status: {summary['status']}")
        
        wastage = analytics_engine.detect_realtime_wastage(rid)
        print(f"   - Realtime Wastage: {wastage['power']}kW ({wastage['status']})")
    
    conn.close()
    print(">>> Verification Complete.")

if __name__ == "__main__":
    db_manager.init_db()
    verify_simulation()
