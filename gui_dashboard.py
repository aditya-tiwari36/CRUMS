import tkinter as tk
from tkinter import ttk, messagebox
import db_manager
import analytics_engine
import matplotlib
matplotlib.use("TkAgg")
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure
import datetime
import data_simulator
import collections
import os
import seaborn as sns


# Setup Seaborn theme for entire app
sns.set_theme(style="whitegrid", palette="pastel")

# Layout Constants
# Layout Constants
PAD_X = 20
PAD_Y = 15
SPACER = 10
ENTRY_WIDTH = 30

# Strict Professional Design System (Color Only Updates)
BG_COLOR = "#f5f7fa"       # Main window background
PANEL_BG = "#ffffff"       # Frames / panels
TEXT_COLOR = "#1f2933"     # Primary text
SECONDARY_TEXT = "#4b5563" # Secondary text
GOOD_COLOR = "#2e7d32"     # Good / Healthy / Normal
WARN_COLOR = "#f9a825"     # Warning / Moderate
CRIT_COLOR = "#c62828"     # Critical / Over-utilized
ACCENT_COLOR = TEXT_COLOR  # Use primary text color for accents

# Typography (Helvetica/Arial Standard) - INCREASED SIZES
HEADER_FONT = ("Helvetica", 24, "bold")
SUBHEADER_FONT = ("Helvetica", 16, "bold")
NORMAL_FONT = ("Helvetica", 12)
Status_FONT = ("Helvetica", 11)

def bind_canvas_mousewheel(canvas, target_frame=None):
    """Enable mouse wheel scrolling for a specific canvas (Tkinter doesn't do this by default)."""
    def _scroll(delta):
        canvas.yview_scroll(delta, "units")

    def on_mousewheel(event):
        if event.delta:
            _scroll(int(-1 * (event.delta / 120)))
        return "break"

    def on_linux_scroll(event):
        if event.num == 4:
            _scroll(-1)
        elif event.num == 5:
            _scroll(1)
        return "break"

    def _bind_all(_event):
        canvas.bind_all("<MouseWheel>", on_mousewheel)
        canvas.bind_all("<Button-4>", on_linux_scroll)
        canvas.bind_all("<Button-5>", on_linux_scroll)

    def _unbind_all(_event):
        canvas.unbind_all("<MouseWheel>")
        canvas.unbind_all("<Button-4>")
        canvas.unbind_all("<Button-5>")

    widgets = [canvas]
    if target_frame is not None:
        widgets.append(target_frame)

    for w in widgets:
        w.bind("<Enter>", _bind_all)
        w.bind("<Leave>", _unbind_all)


class MainWindow(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("College Resource Utilization Monitoring System")
        self.geometry("1100x850")
        self.configure(bg=BG_COLOR)
        
        # Style Configuration
        style = ttk.Style()
        style.theme_use('clam')
        
        # Global defaults
        style.configure(".", background=BG_COLOR, foreground=TEXT_COLOR, font=NORMAL_FONT)
        style.configure("TFrame", background=PANEL_BG)
        style.configure("TLabel", background=PANEL_BG, foreground=TEXT_COLOR, font=NORMAL_FONT)
        style.configure("TLabelframe", background=PANEL_BG, relief="solid", borderwidth=1)
        style.configure("TLabelframe.Label", background=PANEL_BG, foreground=TEXT_COLOR, font=SUBHEADER_FONT)
        
        # Buttons
        # Primary Action - Increased Font
        style.configure("Primary.TButton", font=("Helvetica", 12, "bold"), padding=8, background=ACCENT_COLOR, foreground=PANEL_BG, borderwidth=1)
        style.map("Primary.TButton", background=[('active', SECONDARY_TEXT)]) 
        
        # Secondary Action - Increased Font
        style.configure("TButton", font=("Helvetica", 12), padding=8)
        
        # Icon Button - Minimal Padding
        style.configure("Icon.TButton", padding=2)
        
        # Heading Styles
        style.configure("Header.TLabel", font=HEADER_FONT, foreground=TEXT_COLOR)
        style.configure("SubHeader.TLabel", font=SUBHEADER_FONT, foreground=SECONDARY_TEXT)
        
        # Load Icons
        # Load and resize icon (subsample(x, y) reduces size by factor x, y)
        raw_icon = tk.PhotoImage(file="images/calender.png")
        self.cal_icon = raw_icon.subsample(20, 20)
        
        # Navigation Menu
        self.create_menu()
        
        # Status Bar
        self.status_var = tk.StringVar()
        self.status_var.set("Ready")
        status_bar = ttk.Label(self, textvariable=self.status_var, relief=tk.SUNKEN, anchor="w", padding=(10, 2), font=Status_FONT)
        status_bar.pack(side="bottom", fill="x")
        
        # Main Container
        self.container = ttk.Frame(self)
        self.container.pack(fill="both", expand=True, padx=PAD_X, pady=PAD_Y)
        
        self.frames = {}
        for F in (DashboardView, AddResourceView, LogUsageView, TimetableView, AnalyticsView, DecisionSummaryView):
            page_name = F.__name__
            frame = F(parent=self.container, controller=self)
            self.frames[page_name] = frame
            frame.grid(row=0, column=0, sticky="nsew")
        
        self.container.grid_rowconfigure(0, weight=1)
        self.container.grid_columnconfigure(0, weight=1)
        
        self.show_frame("DashboardView")

    def set_status(self, msg):
        self.status_var.set(msg)

    def create_menu(self):
        menubar = tk.Menu(
            self,
            font=("Helvetica", 16, "bold"),
            bg="#000000",
            fg="#ffffff",
            activebackground="#000000",
            activeforeground="#ffffff",
        )
        
        nav_menu = tk.Menu(
            menubar,
            tearoff=0,
            font=("Helvetica", 16),
            bg="#000000",
            fg="#ffffff",
            activebackground="#000000",
            activeforeground="#ffffff",
        )
        nav_menu.add_command(label="Dashboard", command=lambda: self.show_frame("DashboardView"))
        nav_menu.add_command(label="Add Resource", command=lambda: self.show_frame("AddResourceView"))
        nav_menu.add_command(label="Log Usage", command=lambda: self.show_frame("LogUsageView"))
        nav_menu.add_command(label="Timetable", command=lambda: self.show_frame("TimetableView"))
        nav_menu.add_command(label="Analytics", command=lambda: self.show_frame("AnalyticsView"))
        nav_menu.add_command(label="Decision Summary", command=lambda: self.show_frame("DecisionSummaryView"))
        nav_menu.add_separator()
        nav_menu.add_command(label="Exit", command=self.quit)
        
        menubar.add_cascade(label="Navigation", menu=nav_menu)
        self.config(menu=menubar)

    def show_frame(self, page_name):
        frame = self.frames[page_name]
        frame.tkraise()
        if hasattr(frame, "refresh"):
            frame.refresh()

class DashboardView(ttk.Frame):
    def __init__(self, parent, controller):
        super().__init__(parent)
        self.controller = controller

        # Scrollable Wrapper
        self.canvas = tk.Canvas(self, bg=BG_COLOR, highlightthickness=0)
        self.scrollbar = ttk.Scrollbar(self, orient="vertical", command=self.canvas.yview)
        self.scrollable_frame = ttk.Frame(self.canvas)
        
        self.scrollable_frame.bind(
            "<Configure>",
            lambda e: self.canvas.configure(
                scrollregion=self.canvas.bbox("all")
            )
        )
        
        self.window_id = self.canvas.create_window((0, 0), window=self.scrollable_frame, anchor="nw")
        
        self.canvas.bind(
            "<Configure>",
            lambda e: self.canvas.itemconfig(self.window_id, width=e.width)
        )
        
        self.canvas.configure(yscrollcommand=self.scrollbar.set)
        
        self.canvas.pack(side="left", fill="both", expand=True)
        self.scrollbar.pack(side="right", fill="y")

        # Mouse wheel scrolling for this canvas (dashboard)
        bind_canvas_mousewheel(self.canvas, self.scrollable_frame)
        
        # 1. Header
        header_frame = ttk.Frame(self.scrollable_frame)
        header_frame.pack(fill="x", padx=PAD_X, pady=(30, 10))
        
        ttk.Label(header_frame, text="College Monitoring Dashboard", style="Header.TLabel").pack(anchor="w")
        ttk.Label(header_frame, text="Executive Overview & Real-time Status", style="SubHeader.TLabel").pack(anchor="w")

        # 2. Quick Actions Bar (Restored & Repositioned)
        qa_bar = ttk.Frame(self.scrollable_frame, padding=(0, 10))
        qa_bar.pack(fill="x", padx=PAD_X, pady=10)
        
        ttk.Button(qa_bar, text="Log New Usage", style="Primary.TButton", command=lambda: controller.show_frame("LogUsageView")).pack(side="left", padx=(0, 10))
        ttk.Button(qa_bar, text="View Analytics", style="Primary.TButton", command=lambda: controller.show_frame("AnalyticsView")).pack(side="left", padx=10)
        ttk.Button(qa_bar, text="Add Resource", style="Primary.TButton", command=lambda: controller.show_frame("AddResourceView")).pack(side="left", padx=10)
        ttk.Button(qa_bar, text="Decision Summary", style="Primary.TButton", command=lambda: controller.show_frame("DecisionSummaryView")).pack(side="left", padx=10)
        ttk.Button(qa_bar, text="Refresh Data", style="Primary.TButton", command=self.refresh).pack(side="right", padx=0)

        # 3. Summary Cards Row
        summary_frame = ttk.Frame(self.scrollable_frame)
        summary_frame.pack(fill="x", padx=PAD_X, pady=20)
        self.create_summary_cards(summary_frame)

        # 3.5 REAL-TIME ENERGY MONITOR (NEW SECTION)
        energy_frame = ttk.LabelFrame(self.scrollable_frame, text="Real-time Energy & Wastage Monitor", padding=15)
        energy_frame.pack(fill="x", padx=PAD_X, pady=10)
        self.create_energy_section(energy_frame)


        # 4. Charts Area (2 Columns)
        self.charts_frame = ttk.Frame(self.scrollable_frame)
        self.charts_frame.pack(fill="both", expand=True, padx=PAD_X, pady=10)
        
        self.left_chart_frame = ttk.LabelFrame(self.charts_frame, text="Utilization & Health Trends", padding=10)
        self.left_chart_frame.pack(side="left", fill="both", expand=True, padx=(0, 10))
        
        self.right_chart_frame = ttk.LabelFrame(self.charts_frame, text="Subject Distribution", padding=10)
        self.right_chart_frame.pack(side="right", fill="both", expand=True, padx=(10, 0))
        
        # 5. Footer
        foot = ttk.Frame(self.scrollable_frame)
        foot.pack(fill="x", pady=30, padx=PAD_X)
        ttk.Label(foot, text="CRUMS System v2.0 | Decision Support Enabled", font=("Helvetica", 9), foreground=SECONDARY_TEXT).pack(side="right")
        
        # Initial Draw
        self.refresh()
        # Keep energy panel synced after simulation runs
        self.schedule_energy_refresh()

    def tkraise(self, aboveThis=None):
        self.refresh()
        super().tkraise(aboveThis)

    def create_summary_cards(self, parent):
        # 5 core metrics for room-centric system with equipment context
        self.cards = {}
        metrics = ["Avg Utilization", "Equipment Utilization", "Underutilized Rooms", "Overloaded Rooms", "Peak Time"]
        
        for metric in metrics:
            card = ttk.LabelFrame(parent, text=metric, padding=15)
            card.pack(side="left", fill="x", expand=True, padx=5)
            
            val_label = ttk.Label(card, text="--", font=("Helvetica", 24, "bold"), foreground=ACCENT_COLOR)
            val_label.pack(anchor="center")
            
            self.cards[metric] = val_label

    def refresh(self):
        # 1. Update Cards
        data = analytics_engine.get_decision_summary()
        equipment_util = self.get_equipment_utilization()
        
        self.cards["Avg Utilization"].config(text=f"{data['avg_utilization']}%")
        self.cards["Equipment Utilization"].config(text=f"{equipment_util}%")
        self.cards["Underutilized Rooms"].config(text=f"{len(data['top_underutilized_rooms'])}")
        self.cards["Overloaded Rooms"].config(text=f"{len(data['top_overloaded_rooms'])}")
        self.cards["Peak Time"].config(text=data['peak_time'].split('(')[0].strip()) 
        
        # 2. Draw Charts
        # 2. Draw Charts
        self.draw_dashboard_charts()
        
        # 3. Update Energy Stats
        self.update_energy_stats()
        
    def schedule_energy_refresh(self):
        # Periodic refresh to reflect latest analytics without changing layout
        self.update_energy_stats()
        self.after(3000, self.schedule_energy_refresh)

    
    def get_equipment_utilization(self):
        """Calculate average equipment utilization across all rooms"""
        try:
            equipment_data = db_manager.get_all_equipment_context()
            if not equipment_data:
                return 0
            total_qty = sum(e['total_quantity'] for e in equipment_data)
            total_used = sum(e['quantity_used'] for e in equipment_data)
            return int((total_used / total_qty * 100)) if total_qty > 0 else 0
        except:
            return 0

    def create_energy_section(self, parent):
        # 3 Columns: Total Power, Waste Alert, Cost
        self.energy_labels = {}
        
        # Grid layout
        parent.columnconfigure(0, weight=1)
        parent.columnconfigure(1, weight=1)
        parent.columnconfigure(2, weight=1)
        
        # Col 1: Live Power
        f1 = ttk.Frame(parent)
        f1.grid(row=0, column=0, sticky="nsew", padx=10)
        ttk.Label(f1, text="Total Active Power (30 Days)", font=("Helvetica", 10)).pack()
        self.energy_labels["power"] = ttk.Label(f1, text="-- kW", font=("Helvetica", 22, "bold"), foreground=TEXT_COLOR)
        self.energy_labels["power"].pack()
        
        # Col 2: Wastage Status
        f2 = ttk.Frame(parent)
        f2.grid(row=0, column=1, sticky="nsew", padx=10)
        ttk.Label(f2, text="Wastage Status", font=("Helvetica", 10)).pack()
        self.energy_labels["wastage"] = ttk.Label(f2, text="--", font=("Helvetica", 16, "bold"), foreground=GOOD_COLOR)
        self.energy_labels["wastage"].pack()
        
        # Col 3: Est. Cost
        f3 = ttk.Frame(parent)
        f3.grid(row=0, column=2, sticky="nsew", padx=10)
        ttk.Label(f3, text="Est. Wasted Cost (30 Days)", font=("Helvetica", 10)).pack()
        self.energy_labels["cost"] = ttk.Label(f3, text="₹ --", font=("Helvetica", 22, "bold"), foreground=CRIT_COLOR)
        self.energy_labels["cost"].pack()
        
        # Row 2: Actionable Suggestions
        ttk.Separator(parent, orient="horizontal").grid(row=1, column=0, columnspan=3, sticky="ew", pady=15)
        
        # Icon + Text
        sug_frame = ttk.Frame(parent)
        sug_frame.grid(row=2, column=0, columnspan=3, sticky="w", padx=10)
        
        ttk.Label(sug_frame, text="💡 SMART RECOMENDATIONS:", font=("Helvetica", 10, "bold"), foreground=WARN_COLOR).pack(anchor="w")
        self.energy_labels["suggestion"] = ttk.Label(sug_frame, text="Analyzing system...", font=("Helvetica", 11, "italic"), foreground=SECONDARY_TEXT)
        self.energy_labels["suggestion"].pack(anchor="w", pady=5)


    def update_energy_stats(self):
        # Use aggregated analytics totals to avoid "zero" live readings outside schedule
        rooms = db_manager.get_all_rooms()
        if not rooms:
            return

        total_kwh = 0.0
        wasted_kwh = 0.0
        total_cost = 0.0
        wasted_rooms = []

        for r in rooms:
            rid = r['room_id']
            stats = analytics_engine.get_power_analytics(rid)
            if not stats:
                continue
            total_kwh += stats['total_kwh']
            wasted_kwh += stats['wasted_kwh']
            total_cost += stats['wasted_cost']
            if stats['wasted_kwh'] > 0:
                wasted_rooms.append(rid)

        # Update UI with aggregated totals (30 days)
        self.energy_labels["power"].config(text=f"{total_kwh:.1f} kWh")
        self.energy_labels["cost"].config(text=f"₹ {total_cost:.2f}")

        if wasted_kwh > 0:
            self.energy_labels["wastage"].config(text=f"WASTED {wasted_kwh:.1f} kWh", foreground=CRIT_COLOR)
            room_list = ", ".join(wasted_rooms[:2])
            if len(wasted_rooms) > 2:
                room_list += "..."
            msg = f"High wastage detected in {room_list}. Review idle power usage."
            self.energy_labels["suggestion"].config(text=msg, foreground=CRIT_COLOR)
        else:
            self.energy_labels["wastage"].config(text="NORMAL", foreground=GOOD_COLOR)
            self.energy_labels["suggestion"].config(text="System operating efficiently. No actions needed.", foreground=GOOD_COLOR)


    def draw_dashboard_charts(self):
        # Clear previous
        for w in self.left_chart_frame.winfo_children(): w.destroy()
        for w in self.right_chart_frame.winfo_children(): w.destroy()
        
        # Fetch data
        logs = db_manager.get_all_logs()
        data = analytics_engine.get_decision_summary()
        
        # Left Chart: Room Utilization Trend
        fig1 = Figure(figsize=(5, 6), dpi=100, facecolor=BG_COLOR)
        ax1 = fig1.add_subplot(111)
        
        # Recent 7 days trend
        dates = sorted(list(set([l['date'] for l in logs])))[-7:] 
        room_counts = [len([l for l in logs if l['date'] == d and l['status'] == 'Used']) for d in dates]
        
        if dates:
            x_pos = range(len(dates))
            sns.barplot(x=list(x_pos), y=room_counts, color=TEXT_COLOR, ax=ax1, alpha=0.8)
            
            ax1.set_title("Room Utilization Trend (Last 7 Days)", fontsize=12, pad=15)
            ax1.set_xlabel("Date", labelpad=10)
            ax1.set_ylabel("Room Classes Used", color=TEXT_COLOR)
            ax1.set_xticks(list(x_pos)) # Fix UserWarning
            ax1.set_xticklabels([d.split('-')[2] for d in dates], rotation=45)
            ax1.tick_params(axis='x', labelsize=9)
            
            sns.despine(ax=ax1)
            fig1.subplots_adjust(bottom=0.25)
            fig1.tight_layout(pad=3.0)
            
            canvas1 = FigureCanvasTkAgg(fig1, master=self.left_chart_frame)
            canvas1.draw()
            canvas1.get_tk_widget().pack(fill="both", expand=True, pady=10)
            
            ttk.Label(self.left_chart_frame, text="Insight: Room utilization patterns over time.", font=("Helvetica", 10, "italic"), foreground=SECONDARY_TEXT).pack(pady=(5, 15))
        else:
             ttk.Label(self.left_chart_frame, text="No usage data available.").pack()

        # Right Chart: Subject Distribution
        fig2 = Figure(figsize=(5, 6), dpi=100, facecolor=BG_COLOR)
        ax2 = fig2.add_subplot(111)
        
        subjects = [l['subject'] for l in logs if l['status'] == 'Used' and l['subject']]
        if subjects:
            subject_counts = collections.Counter(subjects)
            subjects_list = list(subject_counts.keys())
            counts_list = list(subject_counts.values())
            
            colors_subj = [TEXT_COLOR, SECONDARY_TEXT, GOOD_COLOR, WARN_COLOR, CRIT_COLOR, TEXT_COLOR]
            bar_colors = [colors_subj[i % len(colors_subj)] for i in range(len(subjects_list))]
            bars = ax2.barh(subjects_list, counts_list, color=bar_colors, edgecolor=PANEL_BG, linewidth=0.5)
            
            ax2.set_title("Subject Distribution", fontsize=12, pad=15)
            ax2.set_xlabel("Number of Classes", labelpad=10)
            
            # Value labels on bars
            for i, (subj, count) in enumerate(zip(subjects_list, counts_list)):
                ax2.text(count + 0.1, i, str(count), va='center', fontsize=9)
            
            sns.despine(ax=ax2, left=True)
            fig2.tight_layout(pad=3.0)
            
            canvas2 = FigureCanvasTkAgg(fig2, master=self.right_chart_frame)
            canvas2.draw()
            canvas2.get_tk_widget().pack(fill="both", expand=True, pady=10)

            ttk.Label(self.right_chart_frame, text="Insight: Course offerings and classroom demand.", font=("Helvetica", 10, "italic"), foreground=SECONDARY_TEXT).pack(pady=(5, 15))
        else:
            ttk.Label(self.right_chart_frame, text="No subject data available.").pack()

class AddResourceView(ttk.Frame):
    def __init__(self, parent, controller):
        super().__init__(parent)
        self.controller = controller
        
        ttk.Label(self, text="Add New Resource", style="Header.TLabel").pack(pady=30)
        
        # Tabs for Room and Equipment
        tab_control = ttk.Notebook(self)
        self.room_tab = ttk.Frame(tab_control, padding=20)
        self.equipment_tab = ttk.Frame(tab_control, padding=20)
        
        tab_control.add(self.room_tab, text='  Add Room  ')
        tab_control.add(self.equipment_tab, text='  Add Equipment  ')
        tab_control.pack(expand=1, fill="both", padx=20, pady=10)
        
        self.init_room_tab()
        self.init_equipment_tab()
    
    def init_room_tab(self):
        # Form Container
        form_frame = ttk.LabelFrame(self.room_tab, text="Room Details", padding=30)
        form_frame.pack(pady=10, ipady=10)
        
        # Grid layout for form with alignment
        ttk.Label(form_frame, text="Room ID:").grid(row=0, column=0, padx=15, pady=15, sticky="e")
        self.room_id_var = tk.StringVar()
        ttk.Entry(form_frame, textvariable=self.room_id_var, width=ENTRY_WIDTH).grid(row=0, column=1, padx=15, pady=15, sticky="w")
        
        ttk.Label(form_frame, text="Room Type:").grid(row=1, column=0, padx=15, pady=15, sticky="e")
        self.type_var = tk.StringVar(value="Classroom")
        ttk.Combobox(form_frame, textvariable=self.type_var, values=["Classroom", "Lab", "Lecture Hall"], width=ENTRY_WIDTH-2).grid(row=1, column=1, padx=15, pady=15, sticky="w")
        
        ttk.Label(form_frame, text="Capacity:").grid(row=2, column=0, padx=15, pady=15, sticky="e")
        self.cap_var = tk.IntVar(value=60)
        ttk.Entry(form_frame, textvariable=self.cap_var, width=ENTRY_WIDTH).grid(row=2, column=1, padx=15, pady=15, sticky="w")
        
        ttk.Button(form_frame, text="Save Room", style="Primary.TButton", command=self.add_room).grid(row=3, column=0, columnspan=2, pady=30)
    
    def init_equipment_tab(self):
        # Form Container
        form_frame = ttk.LabelFrame(self.equipment_tab, text="Equipment Details", padding=30)
        form_frame.pack(pady=10, ipady=10)
        
        # Equipment Type
        ttk.Label(form_frame, text="Equipment Type:").grid(row=0, column=0, padx=15, pady=15, sticky="e")
        self.eq_type_var = tk.StringVar(value="AC")
        ttk.Combobox(form_frame, textvariable=self.eq_type_var, values=["AC", "Projector", "PC", "Lights", "Lab Instruments", "Water Cooler", "Face ID"], width=ENTRY_WIDTH-2).grid(row=0, column=1, padx=15, pady=15, sticky="w")
        
        # Quantity
        ttk.Label(form_frame, text="Quantity:").grid(row=1, column=0, padx=15, pady=15, sticky="e")
        self.eq_qty_var = tk.IntVar(value=1)
        ttk.Entry(form_frame, textvariable=self.eq_qty_var, width=ENTRY_WIDTH).grid(row=1, column=1, padx=15, pady=15, sticky="w")
        
        # Room (Optional)
        ttk.Label(form_frame, text="Linked to Room (Optional):").grid(row=2, column=0, padx=15, pady=15, sticky="e")
        self.eq_room_var = tk.StringVar(value="Common Areas")
        self.eq_room_cb = ttk.Combobox(form_frame, textvariable=self.eq_room_var, width=ENTRY_WIDTH-2)
        self.eq_room_cb.grid(row=2, column=1, padx=15, pady=15, sticky="w")
        
        ttk.Button(form_frame, text="Save Equipment", style="Primary.TButton", command=self.add_equipment).grid(row=3, column=0, columnspan=2, pady=30)
    
    def refresh(self):
        # Update room list for equipment dropdown
        rooms = db_manager.get_all_rooms()
        room_ids = ["Common Areas"] + [r['room_id'] for r in rooms]
        self.eq_room_cb['values'] = room_ids
    
    def tkraise(self):
        # Refresh room list when switching to this tab
        self.refresh()
        super().tkraise()
        
    def add_room(self):
        r_id = self.room_id_var.get()
        if not r_id:
            messagebox.showerror("Error", "Room ID is required")
            return
        
        try:
            capacity = self.cap_var.get()
        except tk.TclError:
            messagebox.showerror("Error", "Capacity must be a valid number")
            return

        db_manager.add_room(r_id, self.type_var.get(), capacity)
        messagebox.showinfo("Success", f"Room {r_id} added successfully!")
        self.controller.set_status("Room saved successfully")
        self.room_id_var.set("")
        self.refresh()
    
    def add_equipment(self):
        eq_type = self.eq_type_var.get()
        try:
            qty = self.eq_qty_var.get()
        except tk.TclError:
            messagebox.showerror("Error", "Quantity must be a valid number")
            return
        
        room_id = self.eq_room_var.get() if self.eq_room_var.get() != "Common Areas" else None
        area_name = "Common Areas" if self.eq_room_var.get() == "Common Areas" else None
        
        # Add to equipment_context table
        db_manager.add_equipment_context(
            room_id=room_id,
            area_name=area_name,
            equipment_type=eq_type,
            total_qty=qty,
            qty_used=0,
            date=datetime.date.today().strftime("%Y-%m-%d"),
            time_slot="09:00-10:00"
        )
        
        messagebox.showinfo("Success", f"Equipment '{eq_type}' (Qty: {qty}) added successfully!")
        self.controller.set_status("Equipment saved successfully")
        self.eq_qty_var.set(1)
        self.eq_type_var.set("AC")

import custom_calendar

class LogUsageView(ttk.Frame):
    def __init__(self, parent, controller):
        super().__init__(parent)
        self.controller = controller
        
        ttk.Label(self, text="Manage Room Bookings", style="Header.TLabel").pack(pady=(20, 10))
        
        # Tabs for Book vs Cancel
        tab_control = ttk.Notebook(self)
        self.book_tab = ttk.Frame(tab_control, padding=20)
        self.cancel_tab = ttk.Frame(tab_control, padding=20)
        
        tab_control.add(self.book_tab, text='  Book Room  ')
        tab_control.add(self.cancel_tab, text='  Cancel Booking  ')
        tab_control.pack(expand=1, fill="both", padx=20, pady=10)
        
        self.init_booking_tab()
        self.init_cancel_tab()
        
    def init_booking_tab(self):
        # Center Form
        form_frame = ttk.LabelFrame(self.book_tab, text="Booking Details", padding=20)
        form_frame.pack(expand=True)
        
        # Room
        ttk.Label(form_frame, text="Select Room:").grid(row=0, column=0, padx=10, pady=10, sticky="e")
        self.room_var = tk.StringVar()
        self.room_cb = ttk.Combobox(form_frame, textvariable=self.room_var, width=ENTRY_WIDTH-2)
        self.room_cb.grid(row=0, column=1, padx=10, pady=10, sticky="w")
        
        # Date
        ttk.Label(form_frame, text="Date:").grid(row=1, column=0, padx=10, pady=10, sticky="e")
        date_frame = ttk.Frame(form_frame)
        date_frame.grid(row=1, column=1, padx=10, pady=10, sticky="w")
        
        self.date_var = tk.StringVar(value=datetime.date.today().strftime("%Y-%m-%d"))
        self.date_entry = ttk.Entry(date_frame, textvariable=self.date_var, width=18)
        self.date_entry.pack(side="left")
        
        # Calendar button
        ttk.Button(date_frame, image=self.controller.cal_icon, style="Icon.TButton", command=lambda: custom_calendar.pick_date(self, self.date_entry)).pack(side="left", padx=5)
        
        # Check Availability
        ttk.Button(form_frame, text="Check Available Slots", command=self.update_slots).grid(row=2, column=0, columnspan=2, pady=10)
        
        # Time
        ttk.Label(form_frame, text="Slot:").grid(row=3, column=0, padx=10, pady=10, sticky="e")
        self.time_var = tk.StringVar()
        self.time_cb = ttk.Combobox(form_frame, textvariable=self.time_var, width=ENTRY_WIDTH-2, state="readonly")
        self.time_cb.grid(row=3, column=1, padx=10, pady=10, sticky="w")
        
        # Subject
        ttk.Label(form_frame, text="Subject:").grid(row=4, column=0, padx=10, pady=10, sticky="e")
        self.sub_var = tk.StringVar()
        ttk.Entry(form_frame, textvariable=self.sub_var, width=ENTRY_WIDTH).grid(row=4, column=1, padx=10, pady=10, sticky="w")
        
        # Count
        ttk.Label(form_frame, text="Count:").grid(row=5, column=0, padx=10, pady=10, sticky="e")
        self.count_var = tk.IntVar()
        ttk.Entry(form_frame, textvariable=self.count_var, width=ENTRY_WIDTH).grid(row=5, column=1, padx=10, pady=10, sticky="w")
        
        ttk.Button(form_frame, text="Confirm Booking", style="Primary.TButton", command=self.log_usage).grid(row=6, column=0, columnspan=2, pady=20)
        
        self.all_slots = ["09:00-10:00", "10:00-11:00", "11:00-12:00", "12:00-13:00", "14:00-15:00", "15:00-16:00"]

    def init_cancel_tab(self):
        center_frame = ttk.LabelFrame(self.cancel_tab, text="Cancellation Form", padding=20)
        center_frame.pack(expand=True)
        
        ttk.Label(center_frame, text="Room ID:").pack(anchor="w", pady=(10, 5))
        self.c_room_var = tk.StringVar()
        self.c_room_cb = ttk.Combobox(center_frame, textvariable=self.c_room_var, width=35)
        self.c_room_cb.pack(pady=5)
        
        ttk.Label(center_frame, text="Date:").pack(anchor="w", pady=(15, 5))
        c_date_frame = ttk.Frame(center_frame)
        c_date_frame.pack(pady=5, fill="x")
        self.c_date_var = tk.StringVar(value=datetime.date.today().strftime("%Y-%m-%d"))
        self.c_date_entry = ttk.Entry(c_date_frame, textvariable=self.c_date_var, width=25)
        self.c_date_entry.pack(side="left")
        
        # Calendar button
        ttk.Button(c_date_frame, image=self.controller.cal_icon, style="Icon.TButton", command=lambda: custom_calendar.pick_date(self, self.c_date_entry)).pack(side="left", padx=5)
        
        # Check Booked Slots Button
        ttk.Button(center_frame, text="Check Booked Slots", command=self.update_cancel_slots).pack(pady=20)
        
        ttk.Label(center_frame, text="Select Slot to Cancel:").pack(anchor="w", pady=(15, 5))
        self.c_time_var = tk.StringVar()
        self.c_time_cb = ttk.Combobox(center_frame, textvariable=self.c_time_var, width=35, state="readonly")
        self.c_time_cb.pack(pady=5)
        
        ttk.Button(center_frame, text="❌ Cancel Booking", style="Primary.TButton", command=self.cancel_booking).pack(pady=20)

    def refresh(self):
        rooms = db_manager.get_all_rooms()
        room_ids = [r['room_id'] for r in rooms]
        self.room_cb['values'] = room_ids
        self.c_room_cb['values'] = room_ids
        self.time_cb.set('')
        self.time_cb['values'] = []

    def update_slots(self):
        r_id = self.room_var.get()
        date = self.date_var.get()
        if not r_id or not date:
            messagebox.showerror("Error", "Please select Room and Date first.")
            return

        booked = db_manager.get_booked_slots(r_id, date)
        available = [s for s in self.all_slots if s not in booked]
        
        if not available:
            messagebox.showinfo("Info", "No slots available for this date.")
            self.time_cb['values'] = []
            self.time_cb.set('')
        else:
            self.time_cb['values'] = available
            self.time_cb.set(available[0])
            messagebox.showinfo("Updated", f"Found {len(available)} available slots.")

    def log_usage(self):
        r_id = self.room_var.get()
        date = self.date_var.get()
        time = self.time_var.get()
        
        if not r_id or not date or not time:
             messagebox.showwarning("Input Error", "Please fill in all required fields.")
             return
             
        if db_manager.is_booked(r_id, date, time):
            messagebox.showwarning("Conflict Detected", f"Room {r_id} is unavailable at {time} on {date}!")
            return
        
        db_manager.add_log(r_id, date, time, self.sub_var.get(), "N/A", self.count_var.get())
        messagebox.showinfo("Confirmed", "Booking logged successfully.")
        self.controller.set_status("Usage recorded")

    def update_cancel_slots(self):
        r_id = self.c_room_var.get()
        date = self.c_date_var.get()
        
        if not r_id or not date:
            messagebox.showerror("Error", "Please select Room and Date first.")
            return

        # Fetch detailed bookings
        bookings = db_manager.get_booked_details(r_id, date)
        
        if not bookings:
             messagebox.showinfo("Info", "No bookings found for this room on this date.")
             self.c_time_cb['values'] = []
             self.c_time_cb.set('')
        else:
             # Format: "09:00-10:00 | Math | 45 Students"
             formatted_slots = [f"{b['time']} | {b['subject']} | {b['count']} Students" for b in bookings]
             self.c_time_cb['values'] = formatted_slots
             self.c_time_cb.set(formatted_slots[0])
             messagebox.showinfo("Updated", f"Found {len(bookings)} booked slots.")

    def cancel_booking(self):
        r_id = self.c_room_var.get()
        date = self.c_date_var.get()
        selection = self.c_time_var.get()
        
        if not r_id or not date or not selection:
             messagebox.showwarning("Input Error", "Please fill in all required fields.")
             return
        
        # Parse time slot from the formatted string "time | subject | count"
        time_slot = selection.split(" | ")[0]
        
        if not messagebox.askyesno("Confirm", f"Are you sure you want to cancel {r_id} at {time_slot} on {date}?"):
            return
            
        success, msg = db_manager.cancel_booking(r_id, date, time_slot)
        if success:
            messagebox.showinfo("Success", msg)
            self.update_cancel_slots() # Refresh list
            self.refresh() # Refresh other tabs if needed
        else:
            messagebox.showerror("Error", msg)

class TimetableView(ttk.Frame):
    def __init__(self, parent, controller):
        super().__init__(parent)
        
        # Header
        ttk.Label(self, text="Master Timetable", style="Header.TLabel").pack(pady=20)
        
        # Filter Frame
        filter_frame = ttk.LabelFrame(self, text="Filter Options", padding=15)
        filter_frame.pack(fill="x", padx=20, pady=10)
        
        # Room Filter
        ttk.Label(filter_frame, text="Room:").pack(side="left", padx=5)
        self.selected_room = tk.StringVar(value="All Rooms")
        self.room_cb = ttk.Combobox(filter_frame, textvariable=self.selected_room, state="readonly", width=15)
        self.room_cb.pack(side="left", padx=5)
        self.room_cb.bind("<<ComboboxSelected>>", self.on_filter_change)
        
        # Date Filter
        ttk.Label(filter_frame, text="Date:").pack(side="left", padx=5)
        self.date_var = tk.StringVar()
        self.date_entry = ttk.Entry(filter_frame, textvariable=self.date_var, width=12)
        self.date_entry.pack(side="left")
        self.date_entry.bind("<Return>", self.on_filter_change)
        
        # Calendar button
        ttk.Button(filter_frame, image=controller.cal_icon, style="Icon.TButton", command=lambda: custom_calendar.pick_date(self, self.date_entry)).pack(side="left", padx=2)
        
        ttk.Button(filter_frame, text="Filter", style="Primary.TButton", command=self.load_data).pack(side="left", padx=15)
        ttk.Button(filter_frame, text="Clear", command=self.clear_date).pack(side="left", padx=2)
        
        # Treeview (Table)
        cols = ("Date", "Time", "Room", "Subject", "Status")
        self.tree = ttk.Treeview(self, columns=cols, show='headings')
        
        # Configure treeview heading style
        style = ttk.Style()
        style.configure("Treeview.Heading", font=("Helvetica", 10, "bold"))
        
        for col in cols:
            self.tree.heading(col, text=col)
            self.tree.column(col, width=120)
            
        # Scrollbar
        scrollbar = ttk.Scrollbar(self, orient=tk.VERTICAL, command=self.tree.yview)
        self.tree.configure(yscroll=scrollbar.set)
        
        scrollbar.pack(side='right', fill='y', padx=(0, 20), pady=10)
        self.tree.pack(side='left', fill='both', expand=True, padx=(20, 0), pady=10)

    def refresh(self):
        # Update rooms list
        rooms = db_manager.get_all_rooms()
        room_ids = ["All Rooms"] + [r['room_id'] for r in rooms]
        self.room_cb['values'] = room_ids
        self.load_data()

    def on_filter_change(self, event=None):
        self.load_data()
        
    def clear_date(self):
        self.date_var.set("")
        self.load_data()

    def load_data(self):
        # Clear existing
        for i in self.tree.get_children():
            self.tree.delete(i)
            
        room_filter = self.selected_room.get()
        date_filter = self.date_var.get().strip()
        data = db_manager.get_timetable_data(room_filter, date_filter)
        
        for row in data:
            self.tree.insert("", "end", values=(row['date'], row['time_slot'], row['room_id'], row['subject'], row['status']))

class AnalyticsView(ttk.Frame):
    def __init__(self, parent, controller):
        super().__init__(parent)
        self.controller = controller
        
        # Header
        ttk.Label(self, text="Analytics Dashboard", style="Header.TLabel").pack(pady=(20, 10))
        
        # Filter Frame
        filter_frame = ttk.LabelFrame(self, text="Analytics Options", padding=15)
        filter_frame.pack(fill="x", padx=20, pady=10)
        
        ttk.Label(filter_frame, text="Filter Room:").pack(side="left", padx=5)
        
        self.selected_room = tk.StringVar(value="All Rooms")
        self.room_cb = ttk.Combobox(filter_frame, textvariable=self.selected_room, state="readonly", width=20)
        self.room_cb.pack(side="left", padx=5)
        self.room_cb.bind("<<ComboboxSelected>>", self.on_filter_change)
        
        # Canvas Container
        self.canvas_frame = ttk.Frame(self)
        self.canvas_frame.pack(fill="both", expand=True, padx=20, pady=(0, 20))
        
    def refresh(self):
        # Update Room List
        rooms = db_manager.get_all_rooms()
        room_ids = ["All Rooms"] + [r['room_id'] for r in rooms]
        self.room_cb['values'] = room_ids
        
        # Trigger redraw
        self.draw_charts()

    def on_filter_change(self, event):
        self.draw_charts()

    def draw_charts(self):
        for widget in self.canvas_frame.winfo_children():
            widget.destroy()
            
        selection = self.selected_room.get()
        
        if selection == "All Rooms":
            # Global view uses full canvas with one figure
            fig = Figure(figsize=(12, 8), dpi=100, facecolor=BG_COLOR)
            self.draw_all_rooms_view(fig)
            canvas = FigureCanvasTkAgg(fig, master=self.canvas_frame)
            canvas.draw()
            canvas.get_tk_widget().pack(fill="both", expand=True)
        else:
            # Single Room View - SPLIT LAYOUT
            # 1. Scrollable Container
            main_scroll = tk.Canvas(self.canvas_frame, bg=BG_COLOR, highlightthickness=0)
            scrollbar = ttk.Scrollbar(self.canvas_frame, orient="vertical", command=main_scroll.yview)
            scrollable_frame = ttk.Frame(main_scroll)
            
            # --- GEOMETRY FIX 4: Stable Scroll Region Update ---
            def update_scroll_region(event):
                main_scroll.configure(scrollregion=main_scroll.bbox("all"))

            scrollable_frame.bind("<Configure>", update_scroll_region)
            
            # --- GEOMETRY FIX 1: Sync Frame Width with Canvas ---
            window_id = main_scroll.create_window((0, 0), window=scrollable_frame, anchor="nw")
            
            def resize_inner_frame(event):
                main_scroll.itemconfig(window_id, width=event.width)
                
            main_scroll.bind("<Configure>", resize_inner_frame)
            main_scroll.configure(yscrollcommand=scrollbar.set)
            
            main_scroll.pack(side="left", fill="both", expand=True)
            scrollbar.pack(side="right", fill="y")

            # Mouse wheel scrolling for analytics canvas
            bind_canvas_mousewheel(main_scroll, scrollable_frame)
            
            # --- FIX: Capacity & Health Info Section ---
            self.draw_capacity_health_info(scrollable_frame, selection)
            
            # --- TOP SECTION: LEGACY CHARTS ---
            top_frame = ttk.Frame(scrollable_frame)
            # --- GEOMETRY FIX 2: No expand=True inside scrollable canvas ---
            top_frame.pack(fill="x", padx=10, pady=10)
            
            # Existing charts figure
            fig_top = Figure(figsize=(10, 8), dpi=100, facecolor=BG_COLOR)
            self.draw_single_room_legacy(fig_top, selection)
            
            canvas_top = FigureCanvasTkAgg(fig_top, master=top_frame)
            canvas_top.draw()
            # --- GEOMETRY FIX 3: Fixed Height for Matplotlib ---
            widget_top = canvas_top.get_tk_widget()
            widget_top.pack(fill="x")
            widget_top.configure(height=700) # Fixed height for charts

            # --- BOTTOM SECTION: POWER ANALYTICS ---
            power_frame = ttk.LabelFrame(scrollable_frame, text="⚡ Power Usage Analytics", padding=15)
            # --- GEOMETRY FIX 2: No expand=True ---
            power_frame.pack(fill="x", padx=20, pady=20)
            
            self.draw_power_analytics_section(power_frame, selection)
        
        self.controller.set_status("Analytics completed")

    def draw_capacity_health_info(self, parent, room_id):
        stats = analytics_engine.get_room_analytics(room_id)
        if not stats: return

        info_frame = ttk.LabelFrame(parent, text=f"Room Details: {room_id}", padding=15)
        info_frame.pack(fill="x", padx=20, pady=(20, 10))
        
        # Grid Layout for Info
        info_frame.columnconfigure(0, weight=1)
        info_frame.columnconfigure(1, weight=1)
        info_frame.columnconfigure(2, weight=1)
        
        # 1. Capacity
        ttk.Label(info_frame, text="CAPACITY", font=("Helvetica", 10, "bold"), foreground=SECONDARY_TEXT).grid(row=0, column=0, sticky="w")
        ttk.Label(info_frame, text=f"{stats['capacity']} Students", font=("Helvetica", 12)).grid(row=1, column=0, sticky="w")

        # 2. Health Score
        ttk.Label(info_frame, text="HEALTH SCORE", font=("Helvetica", 10, "bold"), foreground=SECONDARY_TEXT).grid(row=0, column=1, sticky="w")
        
        score = stats['health_score']
        color = GOOD_COLOR if score > 70 else WARN_COLOR if score > 40 else CRIT_COLOR
        ttk.Label(info_frame, text=f"{score}/100", font=("Helvetica", 16, "bold"), foreground=color).grid(row=1, column=1, sticky="w")
        
        # 3. Status
        ttk.Label(info_frame, text="CURRENT STATUS", font=("Helvetica", 10, "bold"), foreground=SECONDARY_TEXT).grid(row=0, column=2, sticky="w")
        status_color = GOOD_COLOR if stats['classification'] == "Optimal" else WARN_COLOR if stats['classification'] == "Underutilized" else CRIT_COLOR
        ttk.Label(info_frame, text=stats['classification'], font=("Helvetica", 12), foreground=status_color).grid(row=1, column=2, sticky="w")

    def draw_single_room_legacy(self, fig, room_id):
        stats = analytics_engine.get_room_analytics(room_id)
        if not stats:
            fig.text(0.5, 0.5, "No Data Available", ha='center')
            return

        # Legacy Layout: 3 Charts
        # Use GridSpec with explicit height ratios
        gs = fig.add_gridspec(2, 2, height_ratios=[1, 1.2], hspace=0.4, wspace=0.3)
        
        # 1. Utilization
        ax1 = fig.add_subplot(gs[0, 0])
        util = stats['avg_utilization']
        colors = [GOOD_COLOR, BG_COLOR]
        if util > 80: colors = [CRIT_COLOR, BG_COLOR]
        if util < 40: colors = [WARN_COLOR, BG_COLOR]
        ax1.pie([util, 100-util], labels=[f"{util}%", ""], colors=colors, startangle=90, wedgeprops=dict(width=0.3))
        ax1.set_title(f"Utilization ({stats['classification']})", fontsize=11, pad=10)
        
        # 2. Activity
        ax2 = fig.add_subplot(gs[0, 1])
        counts = stats['trend']
        # --- FIX: Show only last 5 days ---
        dates = sorted(counts.keys())[-5:]
        vals = [counts[d] for d in dates]
        if dates:
            # Fix Future warnings by assigning x to hue and legend=False
            sns.barplot(x=dates, y=vals, hue=dates, legend=False, ax=ax2, palette=[TEXT_COLOR, SECONDARY_TEXT, GOOD_COLOR, WARN_COLOR, CRIT_COLOR])
            ax2.set_title("Activity Trend (Past 5 Days)", fontsize=11, pad=10)
            ax2.set_xlabel("")
            ax2.tick_params(axis='x', rotation=45, labelsize=8)
            sns.despine(ax=ax2)

        # 3. Subjects
        ax3 = fig.add_subplot(gs[1, :])
        sub_counts = stats['subject_counts']
        if sub_counts:
            # Fix Future warnings
            x_vals = list(sub_counts.values())
            y_vals = list(sub_counts.keys())
            sns.barplot(x=x_vals, y=y_vals, hue=y_vals, legend=False, ax=ax3, palette=[TEXT_COLOR, SECONDARY_TEXT, GOOD_COLOR, WARN_COLOR, CRIT_COLOR])
            ax3.set_title("Subject Distribution", fontsize=11, pad=10)
            ax3.tick_params(labelsize=9)
            sns.despine(ax=ax3)
        else:
            ax3.text(0.5, 0.5, "No Logs", ha='center')
            
        fig.tight_layout(pad=3.0, h_pad=3.0)

    def draw_power_analytics_section(self, parent, room_id):
        stats = analytics_engine.get_power_analytics(room_id)
        if not stats:
            ttk.Label(parent, text="No Power Data Available").pack()
            return
            
        # Layout: Top Row (Metrics), Bottom Row (Trend Chart)
        
        # --- METRICS ROW ---
        metrics_frame = ttk.Frame(parent)
        metrics_frame.pack(fill="x", pady=(0, 20))
        metrics_frame.columnconfigure(0, weight=1)
        metrics_frame.columnconfigure(1, weight=1)
        metrics_frame.columnconfigure(2, weight=1)
        
        # Col 1: Consumption
        c1 = ttk.Frame(metrics_frame)
        c1.grid(row=0, column=0, sticky="n")
        ttk.Label(c1, text="CONSUMPTION", font=("Helvetica", 10, "bold"), foreground=SECONDARY_TEXT).pack(anchor="w")
        ttk.Label(c1, text=f"Daily:  {stats['daily_kwh']} kWh").pack(anchor="w")
        ttk.Label(c1, text=f"Weekly: {stats['weekly_kwh']} kWh").pack(anchor="w")
        ttk.Label(c1, text=f"Monthly:{stats['monthly_kwh']} kWh").pack(anchor="w")
        
        # Col 2: Cost & Efficiency
        c2 = ttk.Frame(metrics_frame)
        c2.grid(row=0, column=1, sticky="n")
        ttk.Label(c2, text="COST & EFFICIENCY", font=("Helvetica", 10, "bold"), foreground=SECONDARY_TEXT).pack(anchor="w")
        ttk.Label(c2, text=f"Total Cost:  ₹{stats['total_cost']}").pack(anchor="w")
        
        waste_color = CRIT_COLOR if stats['wasted_pct'] > 10 else GOOD_COLOR
        ttk.Label(c2, text=f"Wasted:    ₹{stats['wasted_cost']} ({stats['wasted_pct']}%)", foreground=waste_color).pack(anchor="w")
        ttk.Label(c2, text=f"Productive: {stats['productive_kwh']} kWh", foreground=GOOD_COLOR).pack(anchor="w")
        
        # Col 3: Peak
        c3 = ttk.Frame(metrics_frame)
        c3.grid(row=0, column=2, sticky="n")
        ttk.Label(c3, text="PEAK USAGE", font=("Helvetica", 10, "bold"), foreground=SECONDARY_TEXT).pack(anchor="w")
        ttk.Label(c3, text=f"Max Power: {stats['peak_power']} kW", font=("Helvetica", 12, "bold")).pack(anchor="w")
        time_str = stats['peak_time'][11:16] if len(stats['peak_time']) > 10 else stats['peak_time']
        ttk.Label(c3, text=f"At Time:   {time_str}").pack(anchor="w")
        
        # --- TREND CHART ROW ---
        # Embed a small Matplotlib figure for the trend
        trend_frame = ttk.Frame(parent)
        trend_frame.pack(fill="x", expand=False, pady=10)
        
        fig = Figure(figsize=(8, 3), dpi=100, facecolor=BG_COLOR)
        ax = fig.add_subplot(111)
        
        trend = stats['trend_data']
        if trend:
            t_times = [t[0] for t in trend]
            t_vals = [t[1] for t in trend]
            
            ax.plot(t_times, t_vals, color=TEXT_COLOR, linewidth=1.5)
            ax.fill_between(t_times, t_vals, color=TEXT_COLOR, alpha=0.1)
            ax.set_title("Power Usage Trend (30 Days)", fontsize=10, loc='left', pad=10)
            ax.grid(True, linestyle=':', alpha=0.5)
            ax.set_ylabel("kW", fontsize=8)
            
            import matplotlib.dates as mdates
            ax.xaxis.set_major_formatter(mdates.DateFormatter('%m-%d'))
            ax.tick_params(labelsize=8)
            sns.despine(ax=ax)
            fig.tight_layout()
            
            canvas = FigureCanvasTkAgg(fig, master=trend_frame)
            canvas.draw()
            widget = canvas.get_tk_widget()
            widget.pack(fill="x")
            widget.configure(height=220) # Fixed height for Trend Chart

    def draw_single_room_view(self, fig, room_id):
        # DEPRECATED - Logic moved to draw_charts and draw_single_room_legacy
        pass

    def draw_all_rooms_view(self, fig):
        fig.suptitle("Overview: All Rooms", fontsize=18, fontweight='bold', color=TEXT_COLOR)
        
        # 1. Health Scores
        ax1 = fig.add_subplot(221)
        rooms = db_manager.get_all_rooms()
        r_ids = [r['room_id'] for r in rooms]
        scores = [analytics_engine.calculate_health_score(r)[0] for r in r_ids]
        
        # Nicer palette: clear distinction but soft colors
        colors = [GOOD_COLOR if s > 70 else WARN_COLOR if s > 40 else CRIT_COLOR for s in scores]
        
        sns.barplot(x=r_ids, y=scores, hue=r_ids, legend=False, palette=colors, ax=ax1, edgecolor=PANEL_BG, linewidth=0.5)
        ax1.set_title("Room Health Scores", fontsize=14, pad=10)
        ax1.set_ylabel("Health Score", fontsize=10)
        ax1.set_xlabel("")
        ax1.tick_params(axis='x', labelsize=9)
        for tick in ax1.get_xticklabels():
            tick.set_rotation(45)
            tick.set_ha('right')
        ax1.grid(axis='y', linestyle=':', alpha=0.6)
        sns.despine(ax=ax1, left=True) # Remove left spine for cleaner look
        
        # 2. Subject Distribution (Global)
        ax2 = fig.add_subplot(222)
        logs = db_manager.get_all_logs()
        subjects = [l['subject'] for l in logs if l['subject']]
        if subjects:
            counts = collections.Counter(subjects)
            top_counts = dict(counts.most_common(5))
            colors = [TEXT_COLOR, SECONDARY_TEXT, GOOD_COLOR, WARN_COLOR, CRIT_COLOR]
            # Explode the first slice slightly
            explode = [0.05] + [0] * (len(top_counts) - 1)
            ax2.pie(top_counts.values(), labels=top_counts.keys(), autopct='%1.1f%%', 
                   colors=colors, startangle=140, explode=explode, textprops={'fontsize': 9})
            ax2.set_title("Top 5 Subjects (Global)", fontsize=14, pad=10)
            
        # 3. Global Activity Trend
        ax3 = fig.add_subplot(212)
        dates = sorted(list(set([l['date'] for l in logs])))[-10:]
        counts = [len([l for l in logs if l['date'] == d]) for d in dates]
        
        if dates:
            sns.lineplot(x=dates, y=counts, marker='o', ax=ax3, linewidth=3, color=TEXT_COLOR, markersize=8)
            ax3.set_title("Global Usage Trend (Last 10 Days)", fontsize=14, pad=10)
            ax3.set_ylabel("Total Classes", fontsize=10)
            ax3.set_xlabel("")
            ax3.tick_params(axis='x', rotation=0, labelsize=9)
            ax3.grid(True, linestyle=':', alpha=0.6)
            sns.despine(ax=ax3)

            # Annotate last point
            last_date, last_count = dates[-1], counts[-1]
            ax3.text(last_date, last_count + 0.5, f"{last_count}", ha='center', fontsize=9, color=TEXT_COLOR, fontweight='bold')
            
        fig.tight_layout(pad=3.0)

    def draw_single_room_view(self, fig, room_id):
        stats = analytics_engine.get_room_analytics(room_id)
        power_stats = analytics_engine.get_power_analytics(room_id)
        
        if not stats:
            fig.text(0.5, 0.5, "No Data Available for this Room", ha='center', fontsize=14, color=SECONDARY_TEXT)
            return

        # 1. Boxed metrics concept using text placement
        ax1 = fig.add_subplot(231)
        ax1.axis('off')
        ax1.text(0.25, 0.7, "Health Score", ha='center', fontsize=11, color=SECONDARY_TEXT)
        ax1.text(0.25, 0.5, f"{stats['health_score']}", ha='center', fontsize=22, weight='bold', color=GOOD_COLOR)
        
        ax1.text(0.75, 0.7, "Avg Occupancy", ha='center', fontsize=11, color=SECONDARY_TEXT)
        ax1.text(0.75, 0.5, f"{int(stats['avg_occupancy'])}", ha='center', fontsize=22, weight='bold', color=TEXT_COLOR)
        
        occupancy_rate = (stats['avg_occupancy'] / stats['capacity']) * 100 if stats['capacity'] else 0
        color_rate = GOOD_COLOR if 40 <= occupancy_rate <= 80 else CRIT_COLOR
        ax1.text(0.5, 0.2, f"Rate: {int(occupancy_rate)}%", ha='center', fontsize=14, color=color_rate, weight='bold',
                 bbox=dict(facecolor=PANEL_BG, edgecolor=SECONDARY_TEXT, boxstyle='round,pad=0.5'))

        # 2. Subject Distribution (Room Specific)
        ax2 = fig.add_subplot(232)
        counts = stats['subject_counts']
        if counts:
            colors = [TEXT_COLOR, SECONDARY_TEXT, GOOD_COLOR, WARN_COLOR, CRIT_COLOR]
            pie_colors = [colors[i % len(colors)] for i in range(len(counts))]
            ax2.pie(counts.values(), labels=counts.keys(), autopct='%1.1f%%', colors=pie_colors, 
                   textprops={'fontsize': 8}, startangle=90)
            ax2.set_title(f"Subjects", fontsize=12, pad=5, fontweight='bold')
        else:
            ax2.text(0.5, 0.5, "No Classes", ha='center', fontsize=10, color=SECONDARY_TEXT)
            ax2.axis('off')
        
        # 3. Equipment Context (NEW)
        ax3 = fig.add_subplot(233)
        equipment_data = db_manager.get_equipment_context_for_room(room_id)
        if equipment_data:
            eq_types = [e['equipment_type'] for e in equipment_data]
            eq_counts = [e['total_quantity'] for e in equipment_data]
            
            colors = [TEXT_COLOR, SECONDARY_TEXT, GOOD_COLOR, WARN_COLOR, CRIT_COLOR]
            bar_colors = [colors[i % len(colors)] for i in range(len(eq_types))]
            sns.barplot(x=eq_types, y=eq_counts, palette=bar_colors, ax=ax3, edgecolor=PANEL_BG, linewidth=0.5)
            ax3.set_title(f"Equipment", fontsize=12, pad=5, fontweight='bold')
            ax3.set_ylabel("Qty", fontsize=9)
            ax3.set_xlabel("")
            ax3.tick_params(axis='x', labelsize=7)
            for tick in ax3.get_xticklabels():
                tick.set_rotation(45)
                tick.set_ha('right')
            ax3.grid(axis='y', linestyle=':', alpha=0.6)
            sns.despine(ax=ax3, left=True)
        else:
            ax3.text(0.5, 0.5, "No Equipment", ha='center', fontsize=10, color=SECONDARY_TEXT)
            ax3.axis('off')

        # 4. Room Specific Trend
        ax4 = fig.add_subplot(212)
        trend = stats['trend'] # List of (date, count)
        if trend:
            # Filter last 10
            trend = trend[-10:]
            dates = [t[0] for t in trend]
            counts = [t[1] for t in trend]
            
            sns.lineplot(x=dates, y=counts, marker='D', ax=ax4, color=TEXT_COLOR, linewidth=2.5, markersize=7)
            ax4.set_title(f"Usage Frequency", fontsize=12, pad=5, fontweight='bold')
            ax4.set_ylabel("Classes", fontsize=10)
            ax4.set_xlabel("")
            ax4.tick_params(axis='x', labelsize=8)
            for tick in ax4.get_xticklabels():
                tick.set_rotation(45)
                tick.set_ha('right')
            ax4.set_ylim(bottom=0)
            ax4.grid(True, linestyle=':', alpha=0.6)
            sns.despine(ax=ax4)
        else:
             ax4.text(0.5, 0.5, "No Usage History", ha='center', fontsize=12, color=SECONDARY_TEXT)
             ax4.axis('off')
        
        fig.tight_layout(pad=3.0)

class DecisionSummaryView(ttk.Frame):
    def __init__(self, parent, controller):
        super().__init__(parent)
        self.controller = controller
        
        # Header area
        header_frame = ttk.Frame(self)
        header_frame.pack(fill="x", pady=20, padx=PAD_X)
        
        ttk.Label(header_frame, text="Decision Support Summary", style="Header.TLabel").pack(side="left")
        ttk.Button(header_frame, text="📄 Generate Text Report", style="Primary.TButton", command=self.generate_report).pack(side="right")
        ttk.Button(header_frame, text="⬇ Download PDF Report", style="Primary.TButton", command=self.generate_pdf_report).pack(side="right", padx=10)
        
        # Scrollable Main Content
        self.canvas = tk.Canvas(self, bg=BG_COLOR, highlightthickness=0)
        scrollbar = ttk.Scrollbar(self, orient="vertical", command=self.canvas.yview)
        
        self.scrollable_frame = ttk.Frame(self.canvas)
        
        self.scrollable_frame.bind("<Configure>", lambda e: self.canvas.configure(scrollregion=self.canvas.bbox("all")))
        self.window_id = self.canvas.create_window((0, 0), window=self.scrollable_frame, anchor="nw")
        self.canvas.bind("<Configure>", lambda e: self.canvas.itemconfig(self.window_id, width=e.width))
        
        self.canvas.configure(yscrollcommand=scrollbar.set)
        
        self.canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        # Mouse wheel scrolling for decision summary canvas
        bind_canvas_mousewheel(self.canvas, self.scrollable_frame)
        
        # 1. Headline KPIs
        self.kpi_frame = ttk.LabelFrame(self.scrollable_frame, text="System KPIs", padding=15)
        self.kpi_frame.pack(fill="x", padx=PAD_X, pady=10)
        
        # 2. Critical Lists using Treeviews for better readability
        lists_frame = ttk.Frame(self.scrollable_frame)
        lists_frame.pack(fill="both", expand=True, padx=PAD_X, pady=10)
        
        # Underutilized Rooms Frame
        underutilized_frame = ttk.LabelFrame(lists_frame, text="🔻 Top Underutilized Rooms (<40%)", padding=15)
        underutilized_frame.pack(side="left", fill="both", expand=True, padx=(0, 10))
        self.underutilized_tree = self.create_treeview(underutilized_frame, ("Room ID", "Utilization", "Context/Reason"))

        # Overloaded Rooms Frame
        overloaded_frame = ttk.LabelFrame(
            lists_frame,
            text="⬆️ Overcrowded Rooms",
            padding=15
        )
        overloaded_frame.pack(side="right", fill="both", expand=True, padx=(10, 0))
        self.overloaded_tree = self.create_treeview(overloaded_frame, ("Room ID", "Utilization", "Context/Reason"))

        # 2.5 Recommendations
        rec_frame = ttk.LabelFrame(self.scrollable_frame, text="Recommendations", padding=15)
        rec_frame.pack(fill="x", padx=PAD_X, pady=10)
        self.create_recommendations_section(rec_frame)

        # 3. Simulation Control
        sim_frame = ttk.LabelFrame(self.scrollable_frame, text="Simulation Mode", padding=15)
        sim_frame.pack(fill="x", padx=PAD_X, pady=30, anchor="s")
        
        ttk.Label(sim_frame, text="Use this to populate database with random realistic data for testing analytics.").pack(side="left", padx=10)
        ttk.Button(sim_frame, text="Populate Simulated Data", command=self.run_simulation).pack(side="right", padx=10)

    def create_treeview(self, parent, columns):
        """Helper to create a styled Treeview."""
        tree = ttk.Treeview(parent, columns=columns, show='headings', height=5)
        
        # Column configuration
        tree.heading(columns[0], text=columns[0])
        tree.column(columns[0], width=80, anchor='w')
        tree.heading(columns[1], text=columns[1])
        tree.column(columns[1], width=80, anchor='center')
        tree.heading(columns[2], text=columns[2])
        tree.column(columns[2], width=250, anchor='w')
        
        # Style
        style = ttk.Style()
        style.configure("Treeview", rowheight=30, font=NORMAL_FONT)
        style.configure("Treeview.Heading", font=("Helvetica", 10, "bold"))
        
        tree.pack(fill="both", expand=True)
        return tree

    def refresh(self):
        # Update KPI Cards
        for widget in self.kpi_frame.winfo_children(): widget.destroy()
        
        data = analytics_engine.get_decision_summary()
        
        self.create_kpi_stat(self.kpi_frame, "Avg Utilization", f"{data['avg_utilization']}%")
        self.create_kpi_stat(self.kpi_frame, "Idle Slots", f"{data['total_idle_slots']}")
        self.create_kpi_stat(self.kpi_frame, "Peak Time", data['peak_time'])
        
        # Update Treeviews
        for tree in [self.underutilized_tree, self.overloaded_tree]:
            for i in tree.get_children():
                tree.delete(i)
        
        # Populate Underutilized Tree
        if not data['top_underutilized_rooms']:
            self.underutilized_tree.insert("", "end", values=("", "None detected", ""))
        else:
            for item in data['top_underutilized_rooms']:
                # Use sentence boundary, not decimal points in percentages
                reason = item['reason'].split('. ', 1)[0]
                values = (item['room_id'], f"{item['utilization']:.1f}%", reason)
                self.underutilized_tree.insert("", "end", values=values)
        
        # Populate Overloaded Tree
        if not data['top_overloaded_rooms']:
            self.overloaded_tree.insert("", "end", values=("", "None detected", ""))
        else:
            for item in data['top_overloaded_rooms']:
                # Use sentence boundary, not decimal points in percentages
                reason = item['reason'].split('. ', 1)[0]
                values = (item['room_id'], f"{item['utilization']:.1f}%", reason)
                self.overloaded_tree.insert("", "end", values=values)

        # Update Recommendations
        self.update_recommendations()

    def create_kpi_stat(self, parent, title, value):
        # Stats layout
        f = ttk.Frame(parent)
        f.pack(side="left", expand=True, fill="x")
        ttk.Label(f, text=title, font=("Helvetica", 10)).pack()
        ttk.Label(f, text=value, font=("Helvetica", 16, "bold"), foreground=ACCENT_COLOR).pack()

    def create_recommendations_section(self, parent):
        self.rec_frame = parent
        self.rec_label = ttk.Label(self.rec_frame, text="Loading recommendations...", font=("Helvetica", 11), foreground=SECONDARY_TEXT)
        self.rec_label.pack(anchor="w")

    def update_recommendations(self):
        recs = analytics_engine.get_recommendations()
        if not recs:
            self.rec_label.config(text="No recommendations available.", foreground=SECONDARY_TEXT)
            return
        # Show up to 3 recommendations in a single block to avoid layout changes
        text = " | ".join(recs[:3])
        self.rec_label.config(text=text, foreground=TEXT_COLOR)

    def run_simulation(self):
        if messagebox.askyesno("Confirm", "This will add sample rooms and logs to your database. Proceed?"):
            # Updated to use the consistent unified simulation
            data_simulator.run_simulation(days=30)
            messagebox.showinfo("Success", "Simulation data populated!")
            self.refresh()
            # Ensure dashboard KPIs/energy cards reflect newly simulated data.
            dash = self.controller.frames.get("DashboardView")
            if dash:
                dash.refresh()

    def generate_report(self):
        report_text = analytics_engine.generate_report_text()
        self.controller.set_status("Report generated")
        
        # Show in a new window
        top = tk.Toplevel(self)
        top.title("Generated Report")
        top.geometry("600x700")
        
        text = tk.Text(top, wrap="word", font=("Consolas", 10))
        text.pack(fill="both", expand=True, padx=10, pady=10)
        text.insert("1.0", report_text)
        text.config(state="disabled")
        
        # Save button
        def save():
            try:
                with open("crums_report.txt", "w") as f:
                    f.write(report_text)
                messagebox.showinfo("Saved", "Report saved to crums_report.txt")
            except Exception as e:
                messagebox.showerror("Error", str(e))
                
        ttk.Button(top, text="Save to File", command=save).pack(pady=10)

    def generate_pdf_report(self):
        try:
            from reportlab.pdfgen import canvas as pdf_canvas
            from reportlab.lib.pagesizes import A4
            from reportlab.pdfbase.pdfmetrics import stringWidth
            from reportlab.lib.utils import ImageReader
        except Exception as e:
            messagebox.showerror("Missing Dependency", f"ReportLab import failed: {e}")
            return

        report_text = analytics_engine.generate_report_text()
        filename = os.path.join(os.path.expanduser("~"), "Downloads", "crums_report.pdf")

        # Simple PDF layout with word wrapping
        c = pdf_canvas.Canvas(filename, pagesize=A4)
        width, height = A4
        left_margin = 50
        right_margin = 50
        top_margin = 50
        bottom_margin = 50
        max_width = width - left_margin - right_margin

        c.setFont("Helvetica", 11)
        y = height - top_margin
        line_height = 14

        def draw_line(text_line):
            nonlocal y
            if y <= bottom_margin:
                c.showPage()
                c.setFont("Helvetica", 11)
                y = height - top_margin
            c.drawString(left_margin, y, text_line)
            y -= line_height

        for raw_line in report_text.splitlines():
            if not raw_line.strip():
                draw_line("")
                continue
            words = raw_line.split(" ")
            current = ""
            for word in words:
                test_line = f"{current} {word}".strip()
                if stringWidth(test_line, "Helvetica", 11) <= max_width:
                    current = test_line
                else:
                    draw_line(current)
                    current = word
            if current:
                draw_line(current)

        # ---- Analytics PDF additions ----
        try:
            from matplotlib.figure import Figure
            from matplotlib.backends.backend_agg import FigureCanvasAgg as FigureCanvas
        except Exception as e:
            c.showPage()
            c.setFont("Helvetica", 12)
            c.drawString(left_margin, height - top_margin, f"Analytics charts unavailable: {e}")
            c.save()
            messagebox.showinfo("PDF Saved", f"Report saved to {filename} (charts unavailable)")
            return

        def save_figure(fig, path):
            canvas = FigureCanvas(fig)
            canvas.draw()
            fig.savefig(path, dpi=150, bbox_inches="tight")

        # Global overview page
        c.showPage()
        c.setFont("Helvetica-Bold", 14)
        c.drawString(left_margin, height - top_margin, "Analytics Overview (All Rooms)")
        fig_overview = Figure(figsize=(8, 6), dpi=100, facecolor=BG_COLOR)
        analytics_view = self.controller.frames.get("AnalyticsView")
        if analytics_view:
            analytics_view.draw_all_rooms_view(fig_overview)
        overview_path = os.path.join("/tmp", "crums_overview.png")
        save_figure(fig_overview, overview_path)
        img = ImageReader(overview_path)
        img_width = width - left_margin - right_margin
        img_height = height - top_margin - bottom_margin - 30
        c.drawImage(img, left_margin, bottom_margin, width=img_width, height=img_height, preserveAspectRatio=True, anchor="n")

        # Per-room pages
        rooms = db_manager.get_all_rooms()
        analytics_view = self.controller.frames.get("AnalyticsView")
        for r in rooms:
            rid = r['room_id']
            stats = analytics_engine.get_room_analytics(rid)
            power_stats = analytics_engine.get_power_analytics(rid)

            c.showPage()
            c.setFont("Helvetica-Bold", 14)
            c.drawString(left_margin, height - top_margin, f"Room Analytics: {rid}")

            c.setFont("Helvetica", 11)
            y_text = height - top_margin - 20
            if stats:
                c.drawString(left_margin, y_text, f"Utilization: {stats['avg_utilization']}% | Health Score: {stats['health_score']} | Status: {stats['classification']}")
                y_text -= 14
                c.drawString(left_margin, y_text, f"Average Occupancy: {int(stats['avg_occupancy'])} | Capacity: {stats['capacity']}")
            else:
                c.drawString(left_margin, y_text, "No room analytics available.")

            # Legacy charts (utilization/activity/subjects)
            fig_room = Figure(figsize=(7.5, 6), dpi=100, facecolor=BG_COLOR)
            if analytics_view:
                analytics_view.draw_single_room_legacy(fig_room, rid)
            room_img_path = os.path.join("/tmp", f"crums_room_{rid}.png")
            save_figure(fig_room, room_img_path)
            img_room = ImageReader(room_img_path)
            img_room_w = width - left_margin - right_margin
            img_room_h = (height - top_margin - bottom_margin) * 0.55
            c.drawImage(img_room, left_margin, bottom_margin + 160, width=img_room_w, height=img_room_h, preserveAspectRatio=True, anchor="n")

            # Power trend chart
            fig_power = Figure(figsize=(7.5, 2.5), dpi=100, facecolor=BG_COLOR)
            ax = fig_power.add_subplot(111)
            if power_stats and power_stats.get('trend_data'):
                t_times = [t[0] for t in power_stats['trend_data']]
                t_vals = [t[1] for t in power_stats['trend_data']]
                ax.plot(t_times, t_vals, color=TEXT_COLOR, linewidth=1.5)
                ax.fill_between(t_times, t_vals, color=TEXT_COLOR, alpha=0.1)
                ax.set_title("Power Usage Trend (30 Days)", fontsize=9, loc='left', pad=6)
                ax.set_ylabel("kW", fontsize=8)
                ax.grid(True, linestyle=':', alpha=0.5)
                import matplotlib.dates as mdates
                ax.xaxis.set_major_formatter(mdates.DateFormatter('%m-%d'))
                ax.tick_params(labelsize=7)
                sns.despine(ax=ax)
                fig_power.tight_layout()
            else:
                ax.text(0.5, 0.5, "No Power Data", ha='center', va='center')
                ax.axis('off')

            power_img_path = os.path.join("/tmp", f"crums_power_{rid}.png")
            save_figure(fig_power, power_img_path)
            img_power = ImageReader(power_img_path)
            c.drawImage(img_power, left_margin, bottom_margin, width=img_room_w, height=130, preserveAspectRatio=True, anchor="n")

        c.save()
        messagebox.showinfo("PDF Saved", f"Report saved to {filename}")
