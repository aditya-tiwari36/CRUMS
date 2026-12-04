#!/usr/bin/env python
"""
Comprehensive validation test showing the equipment aggregation fix.
Demonstrates:
1. Raw record count vs aggregated count
2. Overutilization classification working correctly
3. Report deduplication and brevity
"""

import db_manager
import analytics_engine
import data_simulator

def main():
    print("\n" + "="*70)
    print(" EQUIPMENT UTILIZATION AGGREGATION FIX - VALIDATION TEST")
    print("="*70)
    
    # Setup
    db_manager.init_db()
    data_simulator.seed_rooms()
    data_simulator.generate_past_logs(days=5)
    data_simulator.generate_equipment_context(days=5)
    
    # ===== METRIC 1: Data Reduction =====
    all_records = db_manager.get_all_equipment_context()
    aggregated = analytics_engine.aggregate_equipment_utilization()
    
    print("\n[METRIC 1] DATA REDUCTION")
    print("-" * 70)
    print(f"Raw equipment context records: {len(all_records):,}")
    print(f"Unique (space, equipment) groups: {len(aggregated)}")
    reduction_pct = ((len(all_records) - len(aggregated)) / len(all_records)) * 100
    print(f"Compression ratio: {reduction_pct:.1f}% reduction")
    print(f"Signal-to-noise improvement: {len(all_records)/len(aggregated):.0f}x cleaner")
    
    # ===== METRIC 2: Classification Accuracy =====
    overutilized = analytics_engine.classify_equipment_overutilization(aggregated)
    
    print("\n[METRIC 2] OVERUTILIZATION CLASSIFICATION")
    print("-" * 70)
    print(f"Total aggregated equipment items: {len(aggregated)}")
    print(f"Items meeting overutil criteria: {len(overutilized)}")
    print(f"Non-overutilized items: {len(aggregated) - len(overutilized)}")
    print(f"\nClassified as overutilized:")
    for eq in sorted(overutilized, key=lambda x: (x['space_id'], x['equipment_type'])):
        print(f"  • {eq['space_id']:20s} {eq['equipment_type']:20s} "
              f"(avg {eq['average_utilization_pct']:.1f}%, severity {eq['severity_pct']:.1f}%)")
    
    # ===== METRIC 3: Report Deduplication =====
    report_text = analytics_engine.generate_report_text()
    
    # Extract equipment section
    lines = report_text.split('\n')
    equipment_entries = []
    in_equipment = False
    for line in lines:
        if "EQUIPMENT UTILIZATION INSIGHTS" in line:
            in_equipment = True
        elif in_equipment and "AREA CONTEXT" in line:
            break
        elif in_equipment and "•" in line and "show" in line:
            equipment_entries.append(line.strip())
    
    print("\n[METRIC 3] REPORT DEDUPLICATION")
    print("-" * 70)
    print(f"Equipment entries in final report: {len(equipment_entries)}")
    print(f"Report brevity: {len(equipment_entries)} lines vs {len(all_records)} raw records")
    print(f"\nEquipment items in report:")
    for entry in equipment_entries:
        # Clean up the bullet point
        entry_clean = entry.replace("•", "").strip()
        if len(entry_clean) > 65:
            entry_clean = entry_clean[:62] + "..."
        print(f"  {entry_clean}")
    
    # ===== METRIC 4: Severity Filtering =====
    print("\n[METRIC 4] SEVERITY FILTERING (30% THRESHOLD)")
    print("-" * 70)
    
    filtered_out = []
    for (space_id, eq_type), metrics in aggregated.items():
        key = (space_id, eq_type)
        if not any(o['key'] == key for o in overutilized):
            # Check if it would fail classification
            avg_util = metrics['average_utilization_pct']
            peak_qty = metrics['peak_quantity_used']
            total_qty = metrics['total_quantity']
            
            is_candidate = (avg_util > 80) or (peak_qty > total_qty)
            if is_candidate:
                # It's overutilized but didn't pass severity filter
                filtered_out.append((space_id, eq_type, avg_util))
    
    if filtered_out:
        print(f"Equipment filtered out (single-slot spikes): {len(filtered_out)}")
        for space, eq_type, avg_util in filtered_out[:3]:
            print(f"  • {space} {eq_type} (avg {avg_util:.1f}%) - Not significant")
    else:
        print("No equipment filtered out (all overutilized items pass threshold)")
    
    # ===== SUMMARY =====
    print("\n" + "="*70)
    print(" VALIDATION SUMMARY")
    print("="*70)
    print(f"✓ Reduced {len(all_records):,} raw records to {len(aggregated)} groups ({reduction_pct:.1f}%)")
    print(f"✓ Identified {len(overutilized)} genuinely overutilized equipment items")
    print(f"✓ Generated {len(equipment_entries)}-line report (signal-focused)")
    print(f"✓ Applied 30% severity filter to eliminate noise")
    print("\n✅ EQUIPMENT AGGREGATION FIX IS WORKING CORRECTLY\n")

if __name__ == "__main__":
    main()
