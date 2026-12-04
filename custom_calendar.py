import tkinter as tk
from tkinter import ttk
import calendar
import datetime

class CalendarDialog(tk.Toplevel):
    def __init__(self, parent, callback):
        super().__init__(parent)
        self.callback = callback
        self.title("Select Date")
        self.geometry("450x400")
        self.resizable(False, False)
        
        self.current_date = datetime.date.today()
        self.year = self.current_date.year
        self.month = self.current_date.month
        
        self.build_ui()
        
        # Center the dialog
        self.transient(parent)
        self.grab_set()
        
    def build_ui(self):
        # Navigation
        nav_frame = ttk.Frame(self)
        nav_frame.pack(fill="x", pady=10)
        
        ttk.Button(nav_frame, text="  <  ", width=5, style="Primary.TButton", command=self.prev_month).pack(side="left", padx=15)
        self.header_label = ttk.Label(nav_frame, text="", font=("Helvetica", 12, "bold"))
        self.header_label.pack(side="left", expand=True)
        ttk.Button(nav_frame, text="  >  ", width=5, style="Primary.TButton", command=self.next_month).pack(side="right", padx=15)
        
        # Calendar Grid
        self.cal_frame = ttk.Frame(self)
        self.cal_frame.pack(expand=True, fill="both", padx=10, pady=5)
        
        # Configure layout weights
        for i in range(7):
            self.cal_frame.columnconfigure(i, weight=1)
        for i in range(8): # Rows including header
            self.cal_frame.rowconfigure(i, weight=1)
        
        self.update_calendar()
        
    def update_calendar(self):
        for widget in self.cal_frame.winfo_children():
            widget.destroy()
            
        # Update Header
        month_name = calendar.month_name[self.month]
        self.header_label.config(text=f"{month_name} {self.year}")
        
        # Weekday Headers
        days = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
        for col, day in enumerate(days):
            ttk.Label(self.cal_frame, text=day, font=("Helvetica", 9, "bold")).grid(row=0, column=col, sticky="nsew")
            
        # Days
        month_cal = calendar.monthcalendar(self.year, self.month)
        for row, week in enumerate(month_cal, 1):
            for col, day in enumerate(week):
                if day != 0:
                    btn = ttk.Button(self.cal_frame, text=str(day), width=3, 
                                   command=lambda d=day: self.select_date(d))
                    btn.grid(row=row, column=col, sticky="nsew")
                    
    def prev_month(self):
        self.month -= 1
        if self.month == 0:
            self.month = 12
            self.year -= 1
        self.update_calendar()
        
    def next_month(self):
        self.month += 1
        if self.month == 13:
            self.month = 1
            self.year += 1
        self.update_calendar()
        
    def select_date(self, day):
        selected = datetime.date(self.year, self.month, day)
        self.callback(selected.strftime("%Y-%m-%d"))
        self.destroy()

def pick_date(parent, entry_widget):
    """Helper to launch calendar and set entry widget text."""
    def set_date(date_str):
        entry_widget.delete(0, tk.END)
        entry_widget.insert(0, date_str)
        # Trigger any bound events (like filter update) if needed
        if hasattr(parent, "on_filter_change"):
            parent.on_filter_change()
            
    CalendarDialog(parent, set_date)
