import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import data_simulator
import db_manager
import analytics_engine


def verify_simulation():
    print(">>> 1. Running Simulation (1 Day)...")
    data_simulator.run_simulation(days=1)

    print(">>> 2. Verifying Database...")
    conn = db_manager.get_connection()
    c = conn.cursor()

    c.execute("SELECT COUNT(*) FROM usage_logs")
    usage_count = c.fetchone()[0]
    print(f"   - Usage Logs: {usage_count} rows")

    c.execute("SELECT COUNT(*) FROM equipment_context")
    equipment_count = c.fetchone()[0]
    print(f"   - Equipment Context: {equipment_count} rows")

    c.execute("SELECT COUNT(*) FROM sensor_readings")
    sensor_count = c.fetchone()[0]
    print(f"   - Sensor Readings: {sensor_count} rows")

    c.execute("SELECT MAX(timestamp) FROM sensor_readings")
    latest = c.fetchone()[0]
    print(f"   - Latest Timestamp: {latest}")
    conn.close()

    print(">>> 3. Verifying Analytics...")
    rooms = db_manager.get_all_rooms()
    if rooms:
        rid = rooms[0]["room_id"]
        print(f"   - Analyzing Room: {rid}")

        summary = analytics_engine.get_room_analytics(rid)
        print(f"   - Utilization: {summary['avg_utilization']}%")
        print(f"   - Health Score: {summary['health_score']}")
        print(f"   - Status: {summary['classification']}")

        wastage = analytics_engine.detect_realtime_wastage(rid)
        print(f"   - Realtime Wastage: {wastage['power']}kW ({wastage['status']})")

    print(">>> Verification Complete.")


if __name__ == "__main__":
    db_manager.init_db()
    verify_simulation()
