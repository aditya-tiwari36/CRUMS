import random
import datetime
import db_manager
import math

# --- Constants & Config ---
ROOMS = [
    ("CS-101", "Classroom", 60),
    ("CS-102", "Classroom", 60),
    ("LB-201", "Lab", 30),
    ("LB-202", "Lab", 40),
    ("LH-301", "Lecture Hall", 120),
    ("LH-302", "Lecture Hall", 120)
]

SUBJECTS = ["Python", "DSA", "DBMS", "OS", "Networks", "AI/ML", "Signal Processing"]
FACULTIES = ["Prof. Smith", "Dr. Johnson", "Prof. Lee", "Dr. Patel", "Ms. Davis", "Mr. White"]
TIME_SLOTS = ["09:00-10:00", "10:00-11:00", "11:00-12:00", "12:00-13:00", "14:00-15:00", "15:00-16:00"]

# Equipment Logic: (Type, DefaultQty, PowerPerUnit_kW)
EQUIPMENT_DEFINITIONS = {
    "Projector": 0.3,
    "AC": 1.5,
    "Lights": 0.04, # 40W LED
    "PC": 0.15,     # 150W
    "Fan": 0.08,
    "Lab Instruments": 0.2
}

# Idle power per unit (kW). Used only during scheduled-but-inactive windows.
# This keeps power deterministic while still reflecting low standby draw.
IDLE_EQUIPMENT_POWER = {
    "Projector": 0.05,
    "AC": 0.2,
    "Lights": 0.0,
    "PC": 0.03,
    "Fan": 0.02,
    "Lab Instruments": 0.02
}

# Keep idle totals inside analytics idle band so wastage isn't reported as zero.
IDLE_TOTAL_MIN = 0.5
IDLE_TOTAL_MAX = 2.0

# Room Equipment Inventory (Static Definition for Simulation)
ROOM_INVENTORY = {
    "Classroom": [("Projector", 1), ("AC", 2), ("Lights", 8), ("Fan", 4)],
    "Lab": [("PC", 30), ("AC", 2), ("Lights", 6), ("Lab Instruments", 10)],
    "Lecture Hall": [("Projector", 2), ("AC", 4), ("Lights", 12), ("Fan", 6)]
}

def seed_rooms():
    """Ensure rooms exist in DB."""
    for r_id, r_type, cap in ROOMS:
        db_manager.add_room(r_id, r_type, cap)
    print("Rooms seeded.")

def run_simulation(days=30):
    """
    Main entry point for simulation.
    Orchestrates the data generation pipeline:
    1. Seed Rooms
    2. Generate Schedule & Equipment Use (Core Source of Truth)
    3. Generate Context Layers (Equipment Metadata)
    4. Generate Real-time Power Data (Derived from #2)
    """
    db_manager.init_db()
    # Simulation data should be clean to avoid mixing legacy noise with deterministic behavior.
    conn = db_manager.get_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM usage_logs")
    cursor.execute("DELETE FROM equipment_context")
    cursor.execute("DELETE FROM sensor_readings")
    conn.commit()
    conn.close()
    seed_rooms()
    
    print(f"Starting simulation for past {days} days...")
    
    # Memory structure to hold the "Truth" for consistency
    # { date_str: { room_id: { slot_index: { 'booked': bool, 'equipment': {type: qty}, 'status': str } } } }
    simulation_state = {}
    # Per-day power multipliers (stable within a day; varies across days/runs)
    day_room_power_factors = {}
    rng = random.Random(datetime.datetime.now().timestamp())

    # --- BEHAVIOR PROFILE (Deterministic per room) ---
    # Assign each room a fixed daily ACTIVE duration to ensure stable utilization.
    room_active_slots = {}
    room_type_by_id = {}
    total_slots = len(TIME_SLOTS)
    room_profile_by_id = {}
    for idx, (room_id, r_type, cap) in enumerate(ROOMS):
        room_type_by_id[room_id] = r_type
        # Some rooms are deliberately underutilized (1-2 active hours)
        if idx % 4 == 0:
            active_hours = 1
        elif idx % 3 == 0:
            active_hours = 2
        else:
            active_hours = 5  # Normal/busy rooms (leave 1 idle slot for realistic wastage)
        max_start = max(total_slots - active_hours, 0)
        start_slot = idx % (max_start + 1) if max_start > 0 else 0
        room_active_slots[room_id] = set(range(start_slot, start_slot + active_hours))
        # Fixed room utilization profile to guarantee underutilized rooms in logs.
        if active_hours <= 2:
            room_profile_by_id[room_id] = "Underutilized"
        elif idx % 3 == 1:
            room_profile_by_id[room_id] = "Overloaded"
        else:
            room_profile_by_id[room_id] = "Normal"
    
    today = datetime.date.today()
    
    # --- PHASE 1: Generate Logistics (Bookings & Equipment Plan) ---
    for i in range(days):
        date_obj = today - datetime.timedelta(days=i)
        date_str = date_obj.strftime("%Y-%m-%d")
        weekday = date_obj.weekday()
        
        simulation_state[date_str] = {}
        day_room_power_factors[date_str] = {}
        
        for room_id, r_type, cap in ROOMS:
            # Keep Sundays off for most rooms, but allow overloaded rooms to run
            # so utilization can exceed 80% with the current analytics formula.
            if weekday == 6 and room_profile_by_id.get(room_id) != "Overloaded":
                continue
            simulation_state[date_str][room_id] = {}
            # Stable per-day multipliers to prevent flatlines without per-interval randomness
            day_room_power_factors[date_str][room_id] = {
                "active_mult": rng.uniform(0.9, 1.05),
                "idle_mult": rng.uniform(0.9, 1.05),
            }
            
            # Determine overall room "Day Profile" (e.g. Busy, Light, Empty)
            # Keep booking randomness, but fix underutilized and overloaded rooms.
            profile = room_profile_by_id.get(room_id, "Normal")
            if profile == "Underutilized":
                day_profile = "Underutilized"
            elif profile == "Overloaded":
                day_profile = "Busy"
            else:
                day_profile = random.choices(
                    ["Busy", "Normal", "Light", "Underutilized"],
                    weights=[0.3, 0.4, 0.2, 0.1]
                )[0]
            
            for slot_idx, slot in enumerate(TIME_SLOTS):
                # 1. Booking Logic based on Profile
                is_booked = False
                booking_prob = 0.0
                
                if day_profile == "Busy": booking_prob = 0.9
                elif day_profile == "Normal": booking_prob = 0.6
                elif day_profile == "Light": booking_prob = 0.3
                else: booking_prob = 0.1 # Underutilized

                # Overloaded rooms should consistently exceed 80% utilization.
                if profile == "Overloaded":
                    booking_prob = 0.95
                
                if random.random() < booking_prob:
                    is_booked = True
                    
                # 2. Logic: Create Log Entry
                status = "Used"
                stud_count = 0
                
                if is_booked:
                    # Occasional Cancellation
                    if random.random() < 0.05:
                        status = "Cancelled"
                        is_booked = False # Power logic treats as empty unless wasted
                    else:
                        occupancy_factor = random.uniform(0.5, 1.1)
                        if day_profile == "Underutilized": occupancy_factor = 0.2
                        stud_count = min(int(cap * occupancy_factor), int(cap * 1.2))
                        
                        db_manager.add_log(
                            room_id, date_str, slot, 
                            random.choice(SUBJECTS), random.choice(FACULTIES), 
                            stud_count, status
                        )
                
                # 3. Logic: Determine Equipment Usage (The "Truth" for Power)
                active_equipment = {}
                inventory = ROOM_INVENTORY.get(r_type, [])
                
                for eq_type, total_qty in inventory:
                    used_qty = 0
                    if status == "Used":
                        # Normal Usage Scaling
                        # AC/Lights often all on regardless of students
                        if eq_type in ["AC", "Lights", "Projector"]:
                            used_qty = total_qty if random.random() > 0.1 else int(total_qty * 0.5)
                        elif eq_type == "PC":
                            # PCs scale with students in Labs
                            if r_type == "Lab":
                                used_qty = min(stud_count, total_qty)
                            else:
                                used_qty = 0
                        else:
                            used_qty = int(total_qty * 0.8) # Fans etc
                    else:
                        # Room Idle/Empty
                        # WASTAGE LOGIC: Chance to leave things ON
                        if random.random() < 0.15: # 15% chance of wastage
                             # "Oh no, someone left the AC on!"
                             if eq_type == "AC": used_qty = 1 
                             if eq_type == "Lights": used_qty = int(total_qty * 0.5)
                        else:
                            used_qty = 0
                    
                    active_equipment[eq_type] = used_qty
                    
                    # Store Context in DB (Aggregated view)
                    if used_qty > 0 or random.random() < 0.1: # Sparse logging to avoid DB bloat
                         db_manager.add_equipment_context(
                            room_id, None, eq_type, total_qty, used_qty, date_str, slot
                        )
                
                # Save state for Phase 2
                simulation_state[date_str][room_id][slot_idx] = {
                    'booked': is_booked,
                    'status': status,
                    'equipment': active_equipment
                }

    print("Logistics generated. Calculating Power Profiles...")

    # --- PHASE 2: Generate Sensor Data (Power) ---
    # Granularity: 15 Minutes (deterministic; no random spikes)
    # We walk through time, look up the State, calculate Power
    
    conn = db_manager.get_connection()
    cursor = conn.cursor()
    
    total_intervals = days * 24 * 4
    
    for i in range(total_intervals):
        # Walking forward from start date might be easier, but let's match 'days ago' logic
        # Actually simplest is to iterate generated dates and fill intervals
        pass
        
    # Re-loop structure to match generated dates
    dates_sorted = sorted(simulation_state.keys())
    for date_str in dates_sorted:
        base_date = datetime.datetime.strptime(date_str, "%Y-%m-%d")
        
        # 24 hours * 4 (15-minute) intervals
        for hour in range(24):
            for interval in range(4): # 0, 15, 30, 45
                minute_val = interval * 15
                timestamp = base_date.replace(hour=hour, minute=minute_val, second=0)
                ts_str = timestamp.strftime("%Y-%m-%d %H:%M:%S")
                
                # Identify Slot Index
                # Slots are 09:00 (0) to 15:00 (5)
                # Map hour to slot
                slot_idx = -1
                if 9 <= hour < 10: slot_idx = 0
                elif 10 <= hour < 11: slot_idx = 1
                elif 11 <= hour < 12: slot_idx = 2
                elif 12 <= hour < 13: slot_idx = 3
                elif 14 <= hour < 15: slot_idx = 4 # Note 13-14 is lunch break usually? Gap in TIME_SLOTS
                elif 15 <= hour < 16: slot_idx = 5
                
                for room_id in ROOMS:
                    rid = room_id[0]
                    r_type = room_type_by_id.get(rid)
                    inventory = ROOM_INVENTORY.get(r_type, [])

                    total_power_kw = 0.0
                    is_occupancy_detected = False

                    # Deterministic room behavior:
                    # ACTIVE within fixed active window; IDLE within schedule; OFF outside schedule.
                    if slot_idx >= 0 and rid in room_active_slots:
                        factors = day_room_power_factors.get(date_str, {}).get(rid, {"active_mult": 1.0, "idle_mult": 1.0})
                        if slot_idx in room_active_slots[rid]:
                            # ACTIVE: full rated power
                            for eq_type, total_qty in inventory:
                                rating = EQUIPMENT_DEFINITIONS.get(eq_type, 0.0)
                                total_power_kw += total_qty * rating
                            total_power_kw *= factors["active_mult"]
                            is_occupancy_detected = True
                        else:
                            # IDLE: idle power if supported, else off
                            for eq_type, total_qty in inventory:
                                idle_rating = IDLE_EQUIPMENT_POWER.get(eq_type, 0.0)
                                total_power_kw += total_qty * idle_rating
                            if total_power_kw > 0:
                                # Clamp to analytics idle band to ensure deterministic idle wastage.
                                total_power_kw = max(IDLE_TOTAL_MIN, min(IDLE_TOTAL_MAX, total_power_kw))
                            total_power_kw *= factors["idle_mult"]
                    else:
                        # OFF: no schedule
                        total_power_kw = 0.0

                    # Cap precision
                    total_power_kw = round(total_power_kw, 3)
                    
                    # Bulk Insert (or optimized one by one)
                    cursor.execute(
                        "INSERT INTO sensor_readings (room_id, timestamp, power_kw, is_occupancy_detected) VALUES (?, ?, ?, ?)",
                        (rid, ts_str, total_power_kw, is_occupancy_detected)
                    )
    
    conn.commit()
    conn.close()
    print("Simulation Data Population Complete.")

if __name__ == "__main__":
    run_simulation(days=30)
