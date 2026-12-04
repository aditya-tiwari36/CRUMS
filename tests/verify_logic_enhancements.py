import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import analytics_engine
import db_manager

def test_logic():
    db_manager.init_db()
    
    print("\n--- Testing Real-time Wastage ---")
    # Test for a known room
    w = analytics_engine.detect_realtime_wastage("CS-101")
    print(f"CS-101 Status: {w}")
    
    print("\n--- Testing Idle Trends ---")
    # Test idle trends
    i = analytics_engine.analyze_idle_trends("CS-101")
    print(f"CS-101 Idle: {i}")
    
    print("\n--- Testing Baseline ---")
    b = analytics_engine.compare_baseline("CS-101")
    print(f"CS-101 Baseline: {b}")
    
    print("\n--- Testing Suggestions ---")
    s = analytics_engine.generate_control_suggestions("CS-101")
    for sug in s:
        print(f"- {sug}")
        
    print("\n--- Testing Phase 2: Power Analytics ---")
    p = analytics_engine.get_power_analytics("CS-101")
    if p:
        print(f"Daily kWh: {p['daily_kwh']}")
        print(f"Wasted Cost: {p['wasted_cost']}")
        print(f"Peak Power: {p['peak_power']} kW")
    else:
        print("No Power Data Found")

if __name__ == "__main__":
    test_logic()
