import warnings
# Suppress SyntaxWarning from third-party libraries (like pytz)
warnings.filterwarnings("ignore", category=SyntaxWarning)

import db_manager
import gui_dashboard
import tkinter as tk

def main():
    # Ensure DB is ready
    db_manager.init_db()
    
    # Launch GUI
    try:
        app = gui_dashboard.MainWindow()
        app.mainloop()
    except tk.TclError as e:
        print(f"Tkinter error (likely due to headless environment): {e}")
        print("GUI code is generated but cannot run in this headless session.")

if __name__ == "__main__":
    main()
