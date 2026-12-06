# AQU-01: Anoxic Event Prediction (Station3)

Computer Programming 1 final project by **Sven James M. Antonio** (`TUPM-26-1833`), Pillar 3: Aquaculture and Hydrobiology.

## Overview
This Flask web application extends the Laboratory Activity 10 starter structure with user authentication (`Sign Up`, `Sign In`, `Sign Out`), a protected workspace (`/students`), a data pipeline (`analysis/pipeline.py`), and a statistical and visual analytics dashboard (`/analytics`).

## Dataset & Scope
- **Topic ID:** `AQU-01`
- **Station Filter:** `Station3`
- **Cleaned Records:** `10,367` rows (`2022-01-02 00:00:00` to `2023-12-01 23:40:00`)
- **Key Metrics Exported:** Descriptive statistics (`mean`, `median`, `sample_std_ddof1`, `sample_var_ddof1`, `iqr`, `min`, `max`, Fisher `skewness`), Pearson correlation (`TEMP` vs. `DO`), Welch's t-test across `label` groups (`0` and `1`), and IQR outlier audit counts (`outputs/tables/aqu01_summary.json` and `outputs/tables/aqu01_group_summary.csv`).
- **Visualizations:** 3 static PNG charts in `outputs/static/` and 2 interactive Play/Pause HTML charts in `outputs/animations/`.

## Setup & Run
1. Open the project folder in VS Code and activate the virtual environment (`venv\Scripts\Activate.ps1` on PowerShell).
2. Install dependencies:
3. Run the Flask server:
4. Open `http://127.0.0.1:5000/` in your browser, register or sign in, and open **AQU-01 Analytics**.

## Limitations
- Observations come from `Station3` sensor records (`2022-2023`) and reflect statistical associations rather than proven causation or real-time field deployment.
- Plotly HTML animations use a CDN script link, so full interactive playback requires internet access when viewing the embedded charts.
