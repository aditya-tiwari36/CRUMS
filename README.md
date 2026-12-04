# CRUMS — Campus Resource Utilization Management System

CRUMS is a desktop application for monitoring and improving how campus spaces are used. Its purpose is to **save campus energy by tracking resource and equipment utilization across rooms and schedules**. It combines a Tkinter GUI, a SQLite data layer, and an analytics engine to surface underutilized rooms, overcrowded sessions, equipment context, energy wastage, and decision-support recommendations.

The project is room-centric: rooms are the primary resource, while equipment and area data (labs, corridors, common areas) act as context that explains room-level insights.

> **Note:** Tkinter was a mandatory project requirement for the GUI, so the interface is intentionally built with Tkinter/ttk rather than another desktop framework.

---

## Features

- **GUI dashboard** — KPI cards and live charts for utilization, equipment usage, and recent activity.
- **Database management** — SQLite schema and helpers for rooms, usage logs, equipment context, energy estimates, and sensor readings.
- **Analytics engine** — room status classification, health scores, occupancy trends, peak-time detection, energy wastage analysis, and control suggestions.
- **Decision support** — prioritized lists of underutilized/overloaded rooms with equipment-informed explanations.
- **Data simulator** — deterministic simulation of schedules, equipment use, and sensor/power readings for demos and testing.
- **Custom calendar** — reusable Tkinter date-picker dialog for booking and filtering.
- **Report generation** — export decision-support reports as plain text or PDF (via ReportLab).
- **Verification suite** — scripts under `tests/` that exercise the database, analytics, simulator, and UI structure.

---

## Tech Stack

| Layer | Technology |
| --- | --- |
| Language | Python 3 |
| GUI | Tkinter / ttk |
| Charts | Matplotlib, Seaborn |
| Database | SQLite (`sqlite3`, standard library) |
| Reports | ReportLab (PDF), plain text |
| Testing / checks | `unittest`, custom verification scripts |

---

## Project Structure

```text
CRM_python/
├── main.py                     # Application entry point
├── gui_dashboard.py            # Tkinter views, dashboard, charts, report export
├── analytics_engine.py         # Metrics, decision support, wastage analysis
├── data_simulator.py           # Deterministic data/energy simulation
├── db_manager.py               # SQLite schema and data access helpers
├── custom_calendar.py          # Reusable date-picker dialog
├── requirements.txt            # Third-party dependencies
├── .env.example                # Example environment variables (safe placeholders)
├── .gitignore
├── LICENSE
├── README.md
├── images/
│   └── calender.png            # App calendar icon
├── docs/
│   └── screenshots/            # Drop GUI screenshots here
│       ├── dashboard.png
│       ├── analytics.png
│       └── reports.png
└── tests/
    ├── __init__.py
    ├── test_analytics_view.py
    ├── validate_equipment_fix.py
    ├── verify_architecture.py
    ├── verify_db_changes.py
    ├── verify_extension.py
    ├── verify_fixes.py
    ├── verify_logic.py
    ├── verify_logic_enhancements.py
    ├── verify_sim.py
    └── verify_ui_enhancements.py
```

---

## Screenshots

> Replace the placeholder files in `docs/screenshots/` with your own GUI captures.

![Dashboard](docs/screenshots/dashboard.png)

![Analytics](docs/screenshots/analytics.png)

![Reports](docs/screenshots/reports.png)

---

## Installation

### Prerequisites

- Python 3.9+
- Tkinter (usually bundled with Python; on Debian/Ubuntu: `sudo apt install python3-tk`)

### Steps

```bash
git clone https://github.com/aditya-tiwari36/CRUMS.git
cd CRUMS

python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate

pip install -r requirements.txt
```

### Configuration

The application works out of the box with a local SQLite database (`crm.db`), which is generated automatically and excluded from version control.

Optional environment variables are documented in `.env.example`. Copy it to `.env` only if you add integrations that need them:

```bash
cp .env.example .env
```

---

## Running the Application

```bash
python main.py
```

The first launch creates `crm.db` and opens the dashboard. Use the sidebar to log usage, view timetables, explore analytics, manage resources, and export reports.

---

## Running the Verification Scripts

The scripts in `tests/` can be run individually:

```bash
python tests/test_analytics_view.py
python tests/verify_architecture.py
python tests/verify_extension.py
```

Some verification scripts rebuild the local database with simulated data. Back up `crm.db` first if it contains data you want to keep.

---

## License

This project is licensed under the MIT License. See [LICENSE](LICENSE) for details.
