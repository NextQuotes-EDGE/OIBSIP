# BMI Calculator and Health Record Tracker

![BMI tracker screenshot](docs/screenshots/bmi_tracker.png)

## Overview
A desktop BMI tracker built with Python, Tkinter, SQLite, and Matplotlib. It calculates BMI, classifies results, stores records locally per user, and displays historical trends.

## Objectives
- Calculate BMI accurately from metric inputs.
- Store and retrieve BMI history per named user.
- Visualize trends with a date-based chart.

## Technology stack
- Python 3.10+
- Tkinter / ttk
- SQLite (`sqlite3`)
- Matplotlib
- `unittest` for tests

## Features
- Input validation for name, weight (kg), and height (m).
- BMI formula: `BMI = weight_kg / (height_m^2)`.
- Result rounded to 2 decimal places.
- Categories: Underweight (<18.5), Normal (18.5–24.9), Overweight (25–29.9), Obese (>=30).
- Color-coded category indicator.
- Multi-user local records (separate histories by name).
- SQLite persistence with constraints, index, and parameterized queries.
- History table and BMI trend chart filtered by selected user.
- Graceful handling of database and chart errors.

## Installation
```bash
python -m pip install -r requirements.txt
```

On Linux, install Tkinter if needed:

```bash
sudo apt-get install python3-tk
```

## How to run
From the `bmi_tracker` directory:

```bash
python main.py
```

## How to use
1. Enter a user name, weight in kg, and height in metres.
2. Click **Calculate & Save**.
3. Select a user and click **Load History** to view records.
4. Click **Show Trend Chart** to view the BMI trend (requires matplotlib).

## Architecture
- `core/bmi.py` — validation, BMI calculation, classification.
- `database/repository.py` — SQLite schema and CRUD operations.
- `charts/plot.py` — Matplotlib trend chart rendering.
- `ui/app.py` — Tkinter dashboard.
- `main.py` — entry point.

## Data storage
Records are stored locally in:

```text
bmi_tracker/data/bmi_records.db
```

Table: `bmi_records` (`id`, `user_name`, `weight_kg`, `height_m`, `bmi`, `category`, `recorded_at`).

## Security and privacy considerations
- BMI/health-related records are stored locally only; no data is transmitted.
- All SQL uses parameterized queries.
- Input validation prevents invalid/unsafe measurements from being stored.
- Database constraints enforce valid ranges and categories.
- Protect the local machine/account because the SQLite file is not encrypted.

## Known limitations
- No authentication between local desktop users (name-based separation only).
- SQLite DB is local and unencrypted.
- BMI is a screening metric and not a medical diagnosis.

## Testing
Run from the `bmi_tracker` directory:

```bash
python -m unittest discover -s tests -v
```
