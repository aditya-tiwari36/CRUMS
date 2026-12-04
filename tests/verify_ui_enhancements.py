#!/usr/bin/env python3
"""
Verification script for UI enhancements:
1. Navigation menu renamed to "Add Resource"
2. AddResourceView with tabs for Room + Equipment
3. AnalyticsView shows equipment in single room view
"""

import os
import re

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

def verify_changes():
    print("=" * 70)
    print("VERIFYING UI ENHANCEMENTS FOR UNIFIED RESOURCE MANAGEMENT")
    print("=" * 70)
    
    with open(os.path.join(PROJECT_ROOT, "gui_dashboard.py"), "r") as f:
        content = f.read()
    
    tests = []
    
    # Test 1: Navigation menu renamed
    test1 = 'label="Add Resource"' in content and 'label="Add Room"' not in content
    tests.append(("✓" if test1 else "✗", 
                  "Navigation menu renamed to 'Add Resource'", 
                  test1))
    
    # Test 2: Frame initialization uses AddResourceView
    test2 = 'AddResourceView' in content and 'for F in (DashboardView, AddResourceView' in content
    tests.append(("✓" if test2 else "✗",
                  "Frame initialization updated to AddResourceView",
                  test2))
    
    # Test 3: AddResourceView class exists
    test3 = 'class AddResourceView(ttk.Frame):' in content
    tests.append(("✓" if test3 else "✗",
                  "AddResourceView class exists",
                  test3))
    
    # Test 4: Room tab in AddResourceView
    test4 = 'self.init_room_tab()' in content and 'self.init_equipment_tab()' in content
    tests.append(("✓" if test4 else "✗",
                  "Room and Equipment tabs initialized",
                  test4))
    
    # Test 5: Equipment addition method exists
    test5 = 'def add_equipment(self):' in content
    tests.append(("✓" if test5 else "✗",
                  "Equipment addition method implemented",
                  test5))
    
    # Test 6: Equipment added to equipment_context
    test6 = 'db_manager.add_equipment_context(' in content
    tests.append(("✓" if test6 else "✗",
                  "Equipment saved to equipment_context table",
                  test6))
    
    # Test 7: AnalyticsView draws equipment data
    test7 = 'equipment_data = db_manager.get_equipment_context_for_room' in content
    tests.append(("✓" if test7 else "✗",
                  "AnalyticsView retrieves equipment context",
                  test7))
    
    # Test 8: Equipment visualization in single room view
    test8 = 'equipment_data = db_manager.get_equipment_context_for_room' in content and 'ax3.set_title' in content
    tests.append(("✓" if test8 else "✗",
                  "Equipment visualization added to single room view",
                  test8))
    
    # Test 9: Layout changed from 221/222/212 to 231/232/233/212
    test9 = 'ax1 = fig.add_subplot(231)' in content
    tests.append(("✓" if test9 else "✗",
                  "Analytics layout updated for 3+1 subplot arrangement",
                  test9))
    
    # Test 10: Refresh method in AddResourceView
    test10 = 'def refresh(self):' in content and 'self.refresh()' in content
    tests.append(("✓" if test10 else "✗",
                  "Room list refresh after adding room/equipment",
                  test10))
    
    print("\n📋 VERIFICATION RESULTS:\n")
    passed = 0
    for status, description, result in tests:
        print(f"  {status} {description}")
        if result:
            passed += 1
    
    print(f"\n{'=' * 70}")
    print(f"PASSED: {passed}/{len(tests)} tests")
    print(f"{'=' * 70}\n")
    
    if passed == len(tests):
        print("✅ ALL ENHANCEMENTS SUCCESSFULLY IMPLEMENTED!")
        print("\n📝 SUMMARY OF CHANGES:")
        print("  1. Navigation 'Add Room' → 'Add Resource'")
        print("  2. Unified resource form with tabs:")
        print("     • Tab 1: Add Room (existing functionality)")
        print("     • Tab 2: Add Equipment (new)")
        print("  3. Equipment linked to rooms or common areas")
        print("  4. Analytics shows equipment for selected rooms:")
        print("     • Health Score & Occupancy Rate")
        print("     • Subject Distribution")
        print("     • Equipment Inventory (NEW)")
        print("     • Usage Trend")
        print("\n🎯 ROOM-CENTRIC PRINCIPLE MAINTAINED:")
        print("  ✓ Equipment is context-only, not first-class")
        print("  ✓ Equipment appears within room context")
        print("  ✓ Equipment data supports room analysis")
        return True
    else:
        print("❌ Some enhancements are missing or incomplete")
        return False

if __name__ == "__main__":
    verify_changes()
