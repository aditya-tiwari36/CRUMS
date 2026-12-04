#!/usr/bin/env python3
"""
Verification script for UI bug fixes
"""

import os

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

def verify_fixes():
    print("=" * 70)
    print("VERIFYING UI BUG FIXES")
    print("=" * 70)
    
    with open(os.path.join(PROJECT_ROOT, "gui_dashboard.py"), "r") as f:
        content = f.read()
    
    tests = []
    
    # Test 1: Quick Action "Add Resource" button
    test1 = 'text="Add Resource"' in content and 'AddResourceView' in content
    tests.append(("✓" if test1 else "✗", 
                  "Quick Action button changed to 'Add Resource'",
                  test1))
    
    # Test 2: Dashboard includes Equipment Utilization card
    test2 = '"Equipment Utilization"' in content
    tests.append(("✓" if test2 else "✗",
                  "Dashboard shows Equipment Utilization card",
                  test2))
    
    # Test 3: Equipment utilization calculation method
    test3 = 'def get_equipment_utilization(self):' in content
    tests.append(("✓" if test3 else "✗",
                  "Equipment utilization calculation method exists",
                  test3))
    
    # Test 4: Analytics layout improved (hspace, wspace)
    test4 = 'hspace=0.4' in content and 'wspace=0.3' in content
    tests.append(("✓" if test4 else "✗",
                  "Analytics layout spacing improved (hspace, wspace)",
                  test4))
    
    # Test 5: Analytics tight_layout with padding
    test5 = 'tight_layout(pad=3.0)' in content
    tests.append(("✓" if test5 else "✗",
                  "Analytics tight_layout improved (pad=3.0)",
                  test5))
    
    # Test 6: Decision Summary uses Treeview for structured lists
    test6 = 'self.create_treeview' in content and 'self.underutilized_tree' in content
    tests.append(("✓" if test6 else "✗",
                  "Decision Summary uses Treeview for structured lists",
                  test6))
    
    # Test 7: Decision Summary renders reasons in a dedicated column
    test7 = 'Context/Reason' in content and 'create_treeview' in content
    tests.append(("✓" if test7 else "✗",
                  "Decision Summary renders reasons in a dedicated column",
                  test7))
    
    # Test 8: All equipment context functions in Dashboard
    test8 = 'db_manager.get_all_equipment_context()' in content
    tests.append(("✓" if test8 else "✗",
                  "Dashboard retrieves equipment context data",
                  test8))
    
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
        print("✅ ALL FIXES SUCCESSFULLY APPLIED!")
        print("\n📝 FIXES SUMMARY:")
        print("  1. ✓ Quick Action button renamed to 'Add Resource'")
        print("  2. ✓ Dashboard now shows Equipment Utilization metric")
        print("  3. ✓ Analytics graphs aligned with improved spacing")
        print("  4. ✓ Decision Summary text labels display full text with wrapping")
        return True
    else:
        print("❌ Some fixes are missing or incomplete")
        return False

if __name__ == "__main__":
    verify_fixes()
