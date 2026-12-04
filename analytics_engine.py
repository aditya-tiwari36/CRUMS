import db_manager
import collections
import datetime
from datetime import timedelta

# --- Decision Support Rules ---
LOW_UTIL_THRESHOLD = 40.0   # Percent
HIGH_UTIL_THRESHOLD = 80.0  # Percent
OVERCROWDING_THRESHOLD = 1.0 # 100% capacity
EQUIPMENT_OVERUTIL_THRESHOLD = 80.0  # Percent (average utilization)
EQUIPMENT_SEVERITY_THRESHOLD = 30.0  # Percent (must be overutilized in 30% of active slots)

# --- Energy Management Rules (NEW) ---
IDLE_POWER_MIN = 0.5 # kW - Lower bound for idle
IDLE_POWER_MAX = 2.0 # kW - Upper bound for idle (varies by room type strictly speaking, but using general)
ACTIVE_POWER_MIN = 2.1 # kW - Anything above this is "Active"
IDLE_TIME_LIMIT_MINS = 30 # Minutes before flagging as Idle usage
ELECTRICITY_RATE = 10.0 # INR per kWh
CRITICAL_IDLE_MINS = 45
WARNING_IDLE_MINS = 20

# ============================================================
# EQUIPMENT UTILIZATION AGGREGATION & CLASSIFICATION
# Aggregate FIRST, then classify. Not per-time-slot reporting.
# ============================================================

def aggregate_equipment_utilization():
    """
    Aggregate equipment usage data by (space_id, equipment_type).
    Returns: {(space_id, equipment_type): {metrics}}
    
    Metrics include:
    - total_quantity: Total available units
    - average_quantity_used: Mean usage across all records
    - peak_quantity_used: Maximum usage observed
    - number_of_active_slots: How many records exist for this equipment
    - total_slots: Total possible slots (for percentage calculation)
    - utilization_pct: Average utilization percentage
    """
    all_context = db_manager.get_all_equipment_context()
    
    if not all_context:
        return {}
    
    # Group by (space_id, equipment_type)
    aggregated = {}
    
    for record in all_context:
        space_id = record['room_id'] or record['area_name'] or 'Unknown'
        equipment_type = record['equipment_type']
        key = (space_id, equipment_type)
        
        if key not in aggregated:
            aggregated[key] = {
                'space_id': space_id,
                'equipment_type': equipment_type,
                'total_quantity': record['total_quantity'],
                'quantities_used': [],
                'records': []
            }
        
        aggregated[key]['quantities_used'].append(record['quantity_used'])
        aggregated[key]['records'].append(record)
    
    # Compute derived metrics
    result = {}
    for key, data in aggregated.items():
        quantities = data['quantities_used']
        total_qty = data['total_quantity']
        
        avg_qty_used = sum(quantities) / len(quantities) if quantities else 0
        peak_qty_used = max(quantities) if quantities else 0
        avg_utilization_pct = (avg_qty_used / total_qty * 100) if total_qty > 0 else 0
        
        result[key] = {
            'space_id': data['space_id'],
            'equipment_type': data['equipment_type'],
            'total_quantity': total_qty,
            'average_quantity_used': round(avg_qty_used, 1),
            'peak_quantity_used': peak_qty_used,
            'number_of_active_slots': len(quantities),
            'average_utilization_pct': round(avg_utilization_pct, 1),
            'records': data['records']
        }
    
    return result

def classify_equipment_overutilization(aggregated_data):
    """
    Classify equipment as overutilized based on aggregated metrics.
    
    Rules:
    - Overutilized if: (avg utilization > 80%) OR (peak quantity > total quantity)
    - Only include if overutilized in at least 30% of active time slots
    - Returns: list of {equipment_key, metrics, classification_reason}
    """
    overutilized = []
    
    for key, metrics in aggregated_data.items():
        total_qty = metrics['total_quantity']
        avg_qty = metrics['average_quantity_used']
        peak_qty = metrics['peak_quantity_used']
        avg_util_pct = metrics['average_utilization_pct']
        num_active_slots = metrics['number_of_active_slots']
        
        # Check overutilization condition
        is_overutilized = (avg_util_pct > EQUIPMENT_OVERUTIL_THRESHOLD) or (peak_qty > total_qty)
        
        if not is_overutilized:
            continue
        
        # Count how many slots the equipment is overutilized
        records = metrics['records']
        overutilized_slots = 0
        
        for record in records:
            qty_used = record['quantity_used']
            slot_utilization = (qty_used / total_qty * 100) if total_qty > 0 else 0
            is_slot_overutilized = (slot_utilization > EQUIPMENT_OVERUTIL_THRESHOLD) or (qty_used > total_qty)
            if is_slot_overutilized:
                overutilized_slots += 1
        
        # Check severity threshold
        severity_pct = (overutilized_slots / num_active_slots * 100) if num_active_slots > 0 else 0
        
        if severity_pct < EQUIPMENT_SEVERITY_THRESHOLD:
            # Not significant enough - ignore single-slot spikes
            continue
        
        reason = ""
        if peak_qty > total_qty:
            reason = f"Peak usage ({peak_qty}) exceeds total capacity ({total_qty})"
        else:
            reason = f"Consistently high utilization (avg {avg_util_pct}%)"
        
        overutilized.append({
            'key': key,
            'space_id': metrics['space_id'],
            'equipment_type': metrics['equipment_type'],
            'total_quantity': total_qty,
            'average_quantity_used': metrics['average_quantity_used'],
            'peak_quantity_used': peak_qty,
            'average_utilization_pct': avg_util_pct,
            'severity_pct': round(severity_pct, 1),
            'reason': reason
        })
    
    return overutilized

def get_all_data_snapshots():
    """Helper to fetch all rooms and logs once to avoid repeated DB calls."""
    rooms = db_manager.get_all_rooms()
    logs = db_manager.get_all_logs()
    return rooms, logs

def analyze_room_status(room, logs):
    """
    Core Logic: Classify a room based on usage logs.
    Returns dict with metrics and classification.
    Equipment context enriches the explanation but does NOT affect classification.
    """
    r_id = room['room_id']
    capacity = room['capacity']
    
    room_logs = [l for l in logs if l['room_id'] == r_id]
    total_slots = len(room_logs)
    
    if total_slots == 0:
        return {
            "room_id": r_id,
            "utilization": 0,
            "status": "No Data",
            "reason": "No usage logs recorded.",
            "total_slots": 0,
            "idle_slots": 0,
            "capacity": capacity
        }
    
    used_logs = [l for l in room_logs if l['status'] == 'Used']
    used_slots = len(used_logs)
    
    # Calculate proper utilization against total possible capacity
    # Assuming 6 slots per day standard
    SLOTS_PER_DAY = 6
    days_analyzed = 30
    if logs:
        dates = sorted(list(set([l['date'] for l in logs])))
        if dates:
            d_start = datetime.datetime.strptime(dates[0], "%Y-%m-%d").date()
            d_end = datetime.datetime.strptime(dates[-1], "%Y-%m-%d").date()
            delta = (d_end - d_start).days + 1
            days_analyzed = max(delta, 1)
            
    total_possible_slots = days_analyzed * SLOTS_PER_DAY
    
    # Cap utilization at 100% just in case of data anomalies
    util_pct = min((used_slots / total_possible_slots) * 100, 100) if total_possible_slots > 0 else 0
    
    # Check for overcrowding
    overcrowded_count = len([l for l in used_logs if l['student_count'] > capacity])
    
    status = "Optimal"
    reason = "Usage is within normal range."
    
    if util_pct < LOW_UTIL_THRESHOLD:
        status = "Underutilized"
        reason = f"Utilization ({util_pct:.1f}%) is below {LOW_UTIL_THRESHOLD}% target."
    elif util_pct > HIGH_UTIL_THRESHOLD:
        status = "Overloaded"
        reason = f"Utilization ({util_pct:.1f}%) exceeds {HIGH_UTIL_THRESHOLD}% limit."
        
    if overcrowded_count > 0:
        if status == "Overloaded":
            reason += f" Also has {overcrowded_count} overcrowded sessions."
        else:
            status = "Overcrowded"
            reason = f"{overcrowded_count} sessions exceeded capacity."

    return {
        "room_id": r_id,
        "utilization": util_pct,
        "status": status,
        "reason": reason,
        "total_slots": total_possible_slots,
        "idle_slots": total_possible_slots - used_slots,
        "capacity": capacity
    }

# ============================================================
# EQUIPMENT CONTEXT ENRICHMENT (NOT CLASSIFICATION)
# Equipment context is used to EXPLAIN room insights, not classify
# ============================================================

def enrich_room_explanation_with_equipment_context(room_id, base_reason):
    """
    Enriches a room's explanation with equipment context.
    Equipment context provides CONTEXT explaining WHY a room is underutilized/overutilized.
    It does NOT change the room's classification.
    Uses AGGREGATED equipment data to avoid duplicates.
    """
    aggregated = aggregate_equipment_utilization()
    
    # Find equipment for this room
    room_equipment = {}
    for (space_id, equipment_type), metrics in aggregated.items():
        if space_id == room_id:
            room_equipment[equipment_type] = metrics['average_utilization_pct']
    
    if not room_equipment:
        return base_reason
    
    # Summarize equipment issues tied to this room
    equipment_notes = []
    for equipment_type, util_pct in room_equipment.items():
        if util_pct < 40:
            equipment_notes.append(f"{equipment_type} underutilized")
        elif util_pct > 80:
            equipment_notes.append(f"{equipment_type} heavily used")
    
    if equipment_notes:
        return f"{base_reason} — Equipment context: {'; '.join(equipment_notes)}"
    return base_reason

def get_area_context_insights():
    """
    Get contextual insights about miscellaneous areas (corridors, etc).
    Uses AGGREGATED equipment data to avoid duplicate per-record reporting.
    These insights appear as annotations in the dashboard/report.
    """
    aggregated = aggregate_equipment_utilization()
    insights = []
    
    # Filter for area equipment (not room equipment)
    for (space_id, equipment_type), metrics in aggregated.items():
        # Area equipment is identified by area_name instead of room_id
        # Common pattern: "Common Areas" or similar
        if 'Common Areas' in space_id or space_id in ['Corridor', 'Hallway']:
            util_pct = metrics['average_utilization_pct']
            if util_pct > 80:
                insights.append(f"{equipment_type} in {space_id} shows consistent use ({util_pct:.0f}%)")
    
    return insights

def get_decision_summary():
    """
    Aggregates system-wide metrics for Decision Summary View.
    ROOMS are the ONLY first-class entities.
    Equipment context enriches explanations but does NOT create parallel analytics.
    """
    rooms, logs = get_all_data_snapshots()
    
    analyses = [analyze_room_status(r, logs) for r in rooms]
    
    # Enrich room explanations with equipment context
    for analysis in analyses:
        analysis['reason'] = enrich_room_explanation_with_equipment_context(
            analysis['room_id'], 
            analysis['reason']
        )
    
    # Sort for Top Lists (ROOMS ONLY)
    underutilized_rooms = sorted(
        [a for a in analyses if a['status'] == "Underutilized"], 
        key=lambda x: x['utilization']
    )[:3]
    
    overloaded_rooms = sorted(
        [a for a in analyses if a['status'] in ("Overloaded", "Overcrowded")], 
        key=lambda x: x['utilization'], 
        reverse=True
    )[:3]
    
    # System Metrics (ROOMS ONLY)
    total_capacity_slots = sum(a['total_slots'] for a in analyses)
    avg_util_rooms = sum(a['utilization'] for a in analyses) / len(analyses) if analyses else 0
    
    total_idle_rooms = sum(a['idle_slots'] for a in analyses)
    
    # Peak Time Slot
    used_logs = [l for l in logs if l['status'] == 'Used']
    if used_logs:
        slot_counts = collections.Counter(l['time_slot'] for l in used_logs)
        peak_slot, peak_count = slot_counts.most_common(1)[0]
        peak_info = f"{peak_slot} ({peak_count} classes)"
    else:
        peak_info = "N/A"
    
    # Get area context insights (miscellaneous areas like corridors)
    area_insights = get_area_context_insights()
        
    return {
        "avg_utilization": round(avg_util_rooms, 1),
        "total_idle_slots": total_idle_rooms,
        "top_underutilized_rooms": underutilized_rooms,
        "top_overloaded_rooms": overloaded_rooms,
        "peak_time": peak_info,
        "area_insights": area_insights
    }

def calculate_health_score(room_id):
    """
    Legacy wrapper for room health.
    Kept for compatibility with existing AnalyticsView charts.
    """
    rooms, logs = get_all_data_snapshots()
    room = next((r for r in rooms if r['room_id'] == room_id), None)
    if not room: return 0, "Error"
    
    analysis = analyze_room_status(room, logs)
    
    # --- Composite Health Score ---
    # Weight 1: Time Utilization (50%)
    # Target is ~70% utilization
    u = analysis['utilization']
    util_score = max(0, 100 - abs(u - 70) * 1.5)
    
    # Weight 2: Occupancy Efficiency (50%)
    r_logs = [l for l in logs if l['room_id'] == room_id and l['status'] == 'Used']
    if r_logs:
        avg_occ_rate = (sum(l['student_count'] for l in r_logs) / len(r_logs)) / room['capacity']
        eff_score = min(avg_occ_rate, 1.0) * 100
    else:
        eff_score = 0
        
    final_score = (util_score * 0.5) + (eff_score * 0.5)
    
    # Penalties
    if analysis['status'] == "Overcrowded":
        final_score -= 10
    
    final_score = max(0, min(final_score, 100))
    
    if final_score >= 80: cat = "Excellent"
    elif final_score >= 50: cat = "Good"
    elif final_score >= 30: cat = "Fair"
    else: cat = "Critical"
        
    return round(final_score, 0), cat

def get_inefficiency_analysis():
    """Returns analysis for Report View."""
    rooms, logs = get_all_data_snapshots()
    analyses = [analyze_room_status(r, logs) for r in rooms]
    
    issues = []
    for a in analyses:
        if a['status'] != "Optimal" and a['status'] != "No Data":
            issues.append({
                "room_id": a['room_id'],
                "issue": a['status'],
                "details": a['reason']
            })
    return issues

def predict_busiest_times():
    """Wrapper for legacy calls."""
    data = get_decision_summary()
    return data['peak_time']

def estimate_energy_waste():
    """Wrapper for legacy calls."""
    data = get_decision_summary()
    return data['total_idle_slots'] * 1.5

def get_recommendations():
    """Generate text recommendations for rooms only."""
    summary = get_decision_summary()
    recs = []
    
    # Room recommendations
    for item in summary['top_underutilized_rooms']:
        recs.append(f"Consider closing {item['room_id']} during off-peak hours (Util: {item['utilization']:.1f}%).")
        
    for item in summary['top_overloaded_rooms']:
        recs.append(f"Shift classes from {item['room_id']} to underutilized rooms.")
    
    # Area context recommendations
    for insight in summary.get('area_insights', []):
        recs.append(f"Monitor {insight} — consider scheduling adjustments.")
        
    if not recs:
        recs.append("System is running efficiently.")
        
    return recs

def get_room_analytics(room_id):
    """Deep dive analytics for a room."""
    rooms, logs = get_all_data_snapshots()
    room = next((r for r in rooms if r['room_id'] == room_id), None)
    if not room: return None
    
    analysis = analyze_room_status(room, logs)
    
    # Get trend data
    r_logs = [l for l in logs if l['room_id'] == room_id and l['status'] == 'Used']
    dates = sorted(list(set([l['date'] for l in r_logs])))
    trend = {}
    for d in dates:
        cnt = len([l for l in r_logs if l['date'] == d])
        trend[d] = cnt
    
    subjects = [l['subject'] for l in r_logs if l['subject']]
    subject_counts = collections.Counter(subjects)
    
    # Avg occupancy
    avg_occ = sum(l['student_count'] for l in r_logs) / len(r_logs) if r_logs else 0
    
    # Enrich with equipment context
    equipment_context = db_manager.get_equipment_context_for_room(room_id)
    context_summary = ""
    if equipment_context:
        context_summary = f"Equipment context: {len(equipment_context)} data points available"
    
    return {
        "room_id": room_id,
        "capacity": room['capacity'],
        "health_score": calculate_health_score(room_id)[0],
        "avg_occupancy": avg_occ,
        "avg_utilization": round(analysis['utilization'], 1), # Added for compatibility
        "classification": analysis['status'], # Added for compatibility
        "subject_counts": dict(subject_counts),
        "trend": trend,
    }

# ============================================================
# NEW: ENERGY WASTAGE & CONTEXT AWARE ANALYTICS
# ============================================================

def detect_realtime_wastage(room_id):
    """
    ENHANCEMENT 1: CONTEXT-AWARE WASTAGE DETECTION
    Logic:
    IF current_power > MIN_POWER_THRESHOLD
    AND current_time NOT within allowed_schedule
    THEN context_wastage = TRUE
    """
    latest_reading = db_manager.get_latest_reading(room_id)
    if not latest_reading:
        return {"status": "No Value", "power": 0.0, "is_wastage": False}
    
    timestamp_str, power, is_occupancy = latest_reading
    # timestamp_str is "YYYY-MM-DD HH:MM:SS"
    ts = datetime.datetime.strptime(timestamp_str, "%Y-%m-%d %H:%M:%S")
    
    # 1. Check Schedule Context
    date_str = ts.strftime("%Y-%m-%d")
    hour = ts.hour
    slot_str = f"{hour:02d}:00-{hour+1:02d}:00"
    
    # Check if booked in usage_logs
    conn = db_manager.get_connection()
    c = conn.cursor()
    c.execute("SELECT 1 FROM usage_logs WHERE room_id=? AND date=? AND time_slot=? AND status='Used'", 
              (room_id, date_str, slot_str))
    is_scheduled = c.fetchone() is not None
    conn.close()
    
    is_wastage = False
    reason = "Normal Usage"
    
    if power > ACTIVE_POWER_MIN:
        if not is_scheduled:
            is_wastage = True
            reason = "High Power usage outside scheduled hours"
    
    return {
        "status": "Wastage" if is_wastage else "Normal",
        "power": power,
        "is_wastage": is_wastage,
        "timestamp": timestamp_str,
        "reason": reason,
        "is_scheduled": is_scheduled
    }

def analyze_idle_trends(room_id):
    """
    ENHANCEMENT 2: IDLE-TIME ACCUMULATOR + COST CALCULATION
    & ENHANCEMENT 3: SEVERITY-BASED ALERT SYSTEM
    
    Scans last 24 hours of sensor data to find current contiguous idle streak.
    """
    readings = db_manager.get_readings_window(room_id, hours=12) # Look back 12 hours
    if not readings:
        return None
        
    # Reverse to find current streak from NOW backwards
    readings.reverse() 
    
    idle_streak_minutes = 0
    total_energy_wasted = 0.0
    
    current_streak_active = True
    
    # We assume readings are 15 mins apart (approx)
    # logic: if power is in IDLE_RANGE, add 15 mins.
    # Stop if power is 0 or Active High
    
    for row in readings:
        ts_str, power = row
        # Parse if needed, but we just need power checking
        if current_streak_active:
            if IDLE_POWER_MIN <= power <= IDLE_POWER_MAX:
                idle_streak_minutes += 15
                # Energy (kWh) = Power (kW) * Time (hours)
                total_energy_wasted += power * (15/60.0)
            elif power > ACTIVE_POWER_MIN:
                # Active usage breaks idle streak
                current_streak_active = False 
            else:
                # Off (0) breaks idle streak
                current_streak_active = False
        else:
            break
            
    cost_wasted = total_energy_wasted * ELECTRICITY_RATE
    
    alert_level = "NORMAL"
    if idle_streak_minutes >= CRITICAL_IDLE_MINS:
        alert_level = "CRITICAL"
    elif idle_streak_minutes >= WARNING_IDLE_MINS:
        alert_level = "WARNING"
        
    return {
        "idle_minutes": idle_streak_minutes,
        "energy_wasted_kwh": round(total_energy_wasted, 2),
        "cost_wasted": round(cost_wasted, 2),
        "alert_level": alert_level
    }

def compare_baseline(room_id):
    """
    ENHANCEMENT 4: BASELINE & EFFICIENCY COMPARISON
    Compare current power with average of same hour over history.
    Since we just generated data, we calculate baseline on the fly or just use simulation knowledge.
    """
    # Simple mockup baseline logic for now as we might not have 30 days of sensor history in DB quickly
    # But let's try a query
    current_status = detect_realtime_wastage(room_id)
    current_power = current_status['power']
    
    # Get average for this room generally
    conn = db_manager.get_connection()
    c = conn.cursor()
    c.execute("SELECT AVG(power_kw) FROM sensor_readings WHERE room_id=? AND power_kw > 0.1", (room_id,))
    avg_pow = c.fetchone()[0]
    conn.close()
    
    if not avg_pow:
        avg_pow = 1.0
        
    deviation = 0.0
    if avg_pow > 0:
        deviation = ((current_power - avg_pow) / avg_pow) * 100
        
    is_inefficient = False
    if current_power > avg_pow * 1.3:
        is_inefficient = True
        
    return {
        "current_power": current_power,
        "baseline_power": round(avg_pow, 2),
        "deviation_pct": round(deviation, 1),
        "is_inefficient": is_inefficient
    }

def generate_control_suggestions(room_id):
    """
    ENHANCEMENT 5: ACTIONABLE CONTROL SUGGESTIONS
    """
    idle_data = analyze_idle_trends(room_id)
    wastage_data = detect_realtime_wastage(room_id)
    
    suggestions = []
    
    if wastage_data['is_wastage']:
        suggestions.append(f"Room {room_id} is consuming {wastage_data['power']}kW outside scheduled hours. Turn off main switch.")
        
    if idle_data and idle_data['idle_minutes'] > WARNING_IDLE_MINS:
        suggestions.append(f"Devices in {room_id} idle for {idle_data['idle_minutes']} mins. Switch off PC/AC to save ₹{idle_data['cost_wasted']}.")
        
    return suggestions


def get_power_analytics(room_id):
    """
    ENHANCEMENT: POWER USAGE ANALYTICS SUBSECTION
    Aggregates granular sensor data into:
    1. Consumption (Daily, Weekly, Monthly)
    2. Productive vs Wasted
    3. Peak Power
    4. Trend Data for Charting
    """
    # 1. Fetch all readings for historical context (last 30 days max for this view)
    conn = db_manager.get_connection()
    c = conn.cursor()
    c.execute('''
        SELECT timestamp, power_kw FROM sensor_readings
        WHERE room_id = ? AND timestamp >= datetime('now', '-30 days')
        ORDER BY timestamp ASC
    ''', (room_id,))
    rows = c.fetchall()
    conn.close()

    if not rows:
        return None

    # Helper objects
    today = datetime.date.today()
    week_start = today - datetime.timedelta(days=today.weekday())
    month_start = today.replace(day=1)

    daily_kwh = 0.0
    weekly_kwh = 0.0
    monthly_kwh = 0.0
    
    total_kwh = 0.0
    wasted_kwh = 0.0
    
    peak_power = 0.0
    peak_time = "N/A"
    
    trend_data = [] # List of (datetime_obj, power)
    
    # Process rows
    # Assumption: Data is ~15 min intervals. 
    # Integration: Energy (kWh) = Power(kW) * (15/60)h
    # Better: Use time delta between actual points if available, but fixed interval is safer for simple sum if consistent.
    # Let's use Delta check.
    
    prev_time = None
    
    for r in rows:
        ts_str, power = r
        ts = datetime.datetime.strptime(ts_str, "%Y-%m-%d %H:%M:%S")
        ts_date = ts.date()
        
        # Track Peak
        if power > peak_power:
            peak_power = power
            peak_time = ts_str

        # Calculate Interval (Hours) from previous point
        # If gap > 1 hour, assume 0 usage in between or just ignore gap (system down?)
        # For simulation data (regular), we can assume 15 mins (0.25h)
        interval_hours = 0.25 
        if prev_time:
            delta = (ts - prev_time).total_seconds() / 3600.0
            if delta < 1.0: # Cap at 1 hour segments to avoid massive jumps if data missing
                interval_hours = delta
        
        energy = power * interval_hours
        
        # Aggregations
        if ts_date == today:
            daily_kwh += energy
        if ts_date >= week_start:
            weekly_kwh += energy
        if ts_date >= month_start:
            monthly_kwh += energy
            
        total_kwh += energy
        
        # Wastage Check (Re-using logic principles but locally for speed or calling helper?)
        # Calling helper 1000 times is slow. Let's do simplified check:
        # Wastage = Power > ACTIVE_MIN and NOT Scheduled (approx via time check or if we extracted Schedule)
        # OR Power in IDLE range.
        
        # Simplified Wastage Logic for Aggregation:
        # If Power in IDLE_RANGE (0.5 - 2.0) -> Potential Wastage
        # If Power > ACTIVE and Night Time (Unscheduled) -> Wastage
        # (This is an approximation for the analytics view)
        
        is_waste = False
        if IDLE_POWER_MIN <= power <= IDLE_POWER_MAX:
             is_waste = True
        elif power > ACTIVE_POWER_MIN:
            # Check simple off-hours (Assuming 9-5 is allowed)
            if not (9 <= ts.hour < 17):
                is_waste = True
        
        if is_waste:
            wasted_kwh += energy
            
        trend_data.append((ts, power))
        prev_time = ts
        
    productive_kwh = total_kwh - wasted_kwh
    productive_kwh = max(0, productive_kwh) # Safety
    
    # Cost
    total_cost = total_kwh * ELECTRICITY_RATE
    wasted_cost = wasted_kwh * ELECTRICITY_RATE
    
    return {
        "daily_kwh": round(daily_kwh, 2),
        "weekly_kwh": round(weekly_kwh, 2),
        "monthly_kwh": round(monthly_kwh, 2),
        "total_kwh": round(total_kwh, 2),
        "wasted_kwh": round(wasted_kwh, 2),
        "productive_kwh": round(productive_kwh, 2),
        "total_cost": round(total_cost, 2),
        "wasted_cost": round(wasted_cost, 2),
        "wasted_pct": round((wasted_cost/total_cost)*100, 1) if total_cost > 0 else 0,
        "peak_power": round(peak_power, 2),
        "peak_time": peak_time,
        "trend_data": trend_data
    }

def generate_report_text():
    """
    Generates a full text report covering rooms and equipment context.
    ROOMS are the primary focus. Equipment provides decision-support insights.
    
    Equipment insights are:
    - AGGREGATED by (space, equipment_type)
    - Deduplicated (one line per space/equipment)
    - Only included if they meet severity thresholds
    - Written in a calm, opinionated style
    """
    summary = get_decision_summary()
    recs = get_recommendations()
    
    # Aggregate and classify equipment utilization
    aggregated_eq = aggregate_equipment_utilization()
    overutilized_eq = classify_equipment_overutilization(aggregated_eq)
    
    report = f"""
==================================================
        CRUMS DECISION SUPPORT REPORT
        Generated: {datetime.datetime.now().strftime('%Y-%m-%d %H:%M')}
==================================================

1. SYSTEM OVERVIEW
------------------
Average Room Utilization:       {summary['avg_utilization']}%
Total Idle Room Slots:          {summary['total_idle_slots']}
Peak Usage Time:                {summary['peak_time']}

2. CRITICAL ISSUES - OVERLOADED ROOMS
--------------------------------------
[!] Action Required:
"""
    if not summary['top_overloaded_rooms']:
        report += "    None detected.\n"
    else:
        for r in summary['top_overloaded_rooms']:
            report += f"    - {r['room_id']}: {r['reason']}\n"
        
    report += "\n3. OPTIMIZATION OPPORTUNITIES - UNDERUTILIZED ROOMS\n"
    report += "----------------------------------------------\n"
    if not summary['top_underutilized_rooms']:
        report += "    None detected.\n"
    else:
        for r in summary['top_underutilized_rooms']:
            report += f"    - {r['room_id']}: {r['reason']}\n"

    # Equipment Insights (NEW - Aggregated & Deduplicated)
    report += "\n4. EQUIPMENT UTILIZATION INSIGHTS\n"
    report += "---------------------------------\n"
    
    if not overutilized_eq:
        report += "    No significant equipment utilization patterns detected.\n"
    else:
        # Sort by space_id for readability
        overutilized_eq.sort(key=lambda x: (x['space_id'], x['equipment_type']))
        
        for eq in overutilized_eq:
            space = eq['space_id']
            equipment = eq['equipment_type']
            avg_util = eq['average_utilization_pct']
            
            # Generate human-readable insight
            if eq['peak_quantity_used'] > eq['total_quantity']:
                insight = f"{space} {equipment}s show peak demand exceeding capacity ({eq['peak_quantity_used']}/{eq['total_quantity']})."
            else:
                insight = f"{space} {equipment}s show consistently high utilization (avg {avg_util}%)."
            
            report += f"    • {insight}\n"

    report += "\n5. AREA CONTEXT INSIGHTS\n"
    report += "------------------------\n"
    if summary.get('area_insights'):
        for insight in summary['area_insights']:
            report += f"    • {insight}\n"
    else:
        report += "    No significant patterns detected in miscellaneous areas.\n"
        
    report += "\n6. RECOMMENDATIONS\n"
    report += "------------------\n"
    for rec in recs:
        report += f"    - {rec}\n"
        
    report += "\n=================================================="
    return report
