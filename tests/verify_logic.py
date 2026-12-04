import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import db_manager
import analytics_engine

def test_backend_logic():
    print("=== STARTING VERIFICATION ===")
    
    # 1. Test Room Creation
    print("\n[TEST] Adding Test Log Room...")
    db_manager.add_room("TEST-101", "Lab", 20)
    rooms = db_manager.get_all_rooms()
    test_room = next((r for r in rooms if r['room_id'] == "TEST-101"), None)
    if test_room:
        print("PASS: Room TEST-101 created.")
    else:
        print("FAIL: Room TEST-101 not found.")

    # 2. Test Conflict Detection
    print("\n[TEST] Conflict Detection...")
    date = "2025-12-01"
    time = "09:00-10:00"
    db_manager.add_log("TEST-101", date, time, "Test Subject", "Dr. Test", 10)
    
    is_conflict = db_manager.is_booked("TEST-101", date, time)
    if is_conflict:
        print("PASS: Conflict correctly detected.")
    else:
        print("FAIL: Conflict not detected.")
        
    # 3. Test Analytics
    print("\n[TEST] Analytics Generation...")
    score, category = analytics_engine.calculate_health_score("TEST-101")
    print(f"Health Score for TEST-101: {score} ({category})")
    
    report = analytics_engine.get_recommendations()
    if isinstance(report, list):
        print(f"PASS: Recommendations generated ({len(report)} found).")
    else:
        print("FAIL: Recommendations failed.")

    print("\n=== VERIFICATION COMPLETE ===")

if __name__ == "__main__":
    test_backend_logic()
