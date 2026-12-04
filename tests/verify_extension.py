#!/usr/bin/env python3
"""
CRUMS System Verification & Demo
Demonstrates the room-centric resource tracking and analytics features.
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import db_manager
import analytics_engine


def print_header(text):
    print("\n" + "=" * 70)
    print(f"  {text}")
    print("=" * 70)


def print_section(text):
    print(f"\n{text}")
    print("-" * 70)


def verify_database():
    print_header("DATABASE SCHEMA VERIFICATION")

    print_section("✓ Rooms in System")
    rooms = db_manager.get_all_rooms()
    for r in rooms:
        print(f"  • {r['room_id']:<15} | Type: {r['room_type']:<15} | Capacity: {r['capacity']}")
    print(f"  Total: {len(rooms)} rooms")

    print_section("✓ Equipment Context in System")
    equipment = db_manager.get_all_equipment_context()
    categories = {}
    for e in equipment:
        categories.setdefault(e["equipment_type"], []).append(e)

    for cat in sorted(categories):
        items = categories[cat]
        print(f"\n  {cat} Context ({len(items)} records):")
        for e in items[:3]:
            loc = e["room_id"] or e["area_name"] or "Shared Resource"
            print(f"    • Qty used: {e['quantity_used']:>3} / {e['total_quantity']:>3} | {loc}")
        if len(items) > 3:
            print(f"    ... {len(items) - 3} more records")

    print(f"\n  Total Equipment Context Records: {len(equipment)}")


def verify_utilization_analysis():
    print_header("UTILIZATION ANALYSIS")

    summary = analytics_engine.get_decision_summary()

    print_section("System-Wide Metrics")
    print(f"  Average Room Utilization:  {summary['avg_utilization']}%")
    print(f"  Peak Time:                 {summary['peak_time']}")
    print(f"  Total Idle Room Slots:     {summary['total_idle_slots']}")

    print_section("Underutilized Rooms (< 40%)")
    if summary["top_underutilized_rooms"]:
        for room in summary["top_underutilized_rooms"]:
            print(f"  • {room['room_id']:<10} | Utilization: {room['utilization']:>6.1f}%")
            print(f"    Reason: {room['reason']}")
    else:
        print("  None detected - all rooms meeting utilization targets")

    print_section("Overloaded Rooms (> 80%)")
    if summary["top_overloaded_rooms"]:
        for room in summary["top_overloaded_rooms"]:
            print(f"  • {room['room_id']:<10} | Utilization: {room['utilization']:>6.1f}%")
            print(f"    Reason: {room['reason']}")
    else:
        print("  None detected - no overcrowding issues")

    print_section("Area Context Insights")
    if summary["area_insights"]:
        for insight in summary["area_insights"]:
            print(f"  • {insight}")
    else:
        print("  No area context insights detected")

    print_section("Aggregated Equipment Utilization")
    aggregated = analytics_engine.aggregate_equipment_utilization()
    overutilized = analytics_engine.classify_equipment_overutilization(aggregated)
    print(f"  Equipment groups tracked: {len(aggregated)}")
    print(f"  Overutilized groups:      {len(overutilized)}")


def verify_recommendations():
    print_header("DECISION SUPPORT RECOMMENDATIONS")

    recommendations = analytics_engine.get_recommendations()
    if not recommendations:
        print("  No recommendations at this time.")
        return

    for i, rec in enumerate(recommendations, 1):
        print(f"\n  {i}. {rec}")


def verify_report_generation():
    print_header("REPORT GENERATION TEST")

    report = analytics_engine.generate_report_text()
    print("\n" + report[:500] + "\n  ...[truncated for display]...\n")

    print(f"\nReport Length: {len(report)} characters")
    print("✓ Report generation successful")


def main():
    print("\n")
    print("╔" + "═" * 68 + "╗")
    print("║" + " " * 68 + "║")
    print("║" + "  CRUMS: Campus Resource Utilization Management System".center(68) + "║")
    print("║" + "  System Verification & Demo".center(68) + "║")
    print("║" + " " * 68 + "║")
    print("╚" + "═" * 68 + "╝")

    try:
        verify_database()
        verify_utilization_analysis()
        verify_recommendations()
        verify_report_generation()

        print_header("SYSTEM STATUS")
        print("\n  ✅ All modules loaded successfully")
        print("  ✅ Database initialized with rooms and equipment context")
        print("  ✅ Analytics pipeline operational")
        print("  ✅ Decision support active")
        print("  ✅ Report generation working")
        print("\n  🎯 System Ready for Deployment")
        print("\n  To launch the GUI, run: python main.py\n")

    except Exception as e:
        print(f"\n❌ Error during verification: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()
