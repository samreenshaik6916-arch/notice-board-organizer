# NOTICE BOARD ORGANIZER
**Smart Local Notice Management System**

An offline-first campus & administration notice management application built with **Python** and **Streamlit**. Manage announcements, automatically compute notice lifecycle statuses (`UPCOMING`, `ACTIVE`, `EXPIRED`), surface real-time warning indicators, search and filter records, visualize analytics, and export multi-format reports—all persisted locally in CSV and JSON files.

---

## Features

- **Dashboard Overview**: Live metric cards (Total, Active, Upcoming, Expired), recent notices table, warning indicators, and distribution charts.
- **Add Notice**: Auto-generated sequential IDs (`N001`, `N002`, ...), strict `DD-MM-YYYY` validation, and automatic status calculation.
- **View, Edit & Delete Notices**: Full tabular listing, detail inspection, inline editing with automatic status recalculation, and deletion confirmation safeguards.
- **Search & Filter**: Keyword search across Title, Description, Category, and Notice ID combined with Category, Priority, Status, and Date Range filters.
- **Analytics**: Real-time Matplotlib charts for Status Distribution (Donut), Category Breakdown (Bar), Priority Distribution (Horizontal Bar), and Monthly Trend (Line).
- **Warning Indicators**: Automatic alerts for expired notices, notices expiring within 3 days, critical/high priority notices, and data anomalies.
- **Reports & Export**: Generate and download real-time CSV, JSON, Plain-Text (`notice_report.txt`), and Markdown (`notice_report.md`) reports.
- **Resilient Offline Storage**: Primary `data/notices.csv` with automatic `data/notices.json` backup and recovery from missing or corrupted files.
- **Terminal Compatibility**: Includes `cli.py` using the exact same modular Python engine.

---

## Technology Used

- **Python 3.10+**
- **Streamlit** (Web Dashboard GUI)
- **Pandas** (Tabular Data Display)
- **Matplotlib** (Analytics Visualizations)
- **Standard Library**: `csv`, `json`, `datetime`, `pathlib`, `re`, `io`, `collections`

---

## Folder Structure

```text
notice-board-organizer/
├── .streamlit/
│   └── config.toml
├── data/
│   ├── notices.csv
│   └── notices.json
├── reports/
│   ├── notice_report.csv
│   ├── notice_report.json
│   ├── notice_report.md
│   └── notice_report.txt
├── tests/
│   └── test_notice_board.py
├── analytics.py
├── app.py
├── bridge.py
├── cli.py
├── database.py
├── export.py
├── Project_Documentation.txt
├── README.md
├── requirements.txt
└── utils.py
```

---

## Installation Instructions

1. Navigate into the project directory:
   ```bash
   cd notice-board-organizer
   ```
2. (Recommended) Create and activate a virtual environment:
   ```bash
   python -m venv venv
   # Windows:
   venv\Scripts\activate
   # macOS / Linux:
   source venv/bin/activate
   ```
3. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

---

## How to Run

Start the Streamlit web application:
```bash
streamlit run app.py
```

Optional terminal interface:
```bash
python cli.py
```

Run automated verification tests:
```bash
python -m unittest discover -s tests -v
```

---

## How to Use

1. **Dashboard**: Review total, active, upcoming, and expired metrics along with live warning alerts.
2. **Add Notice**: Enter title, description, category, priority, and `DD-MM-YYYY` dates. Status is assigned automatically.
3. **View Notices**: Select any notice from the table to inspect details, edit fields, or confirm deletion.
4. **Search & Filter**: Enter keywords like `exam` or filter by Category, Priority, Status, or Date range.
5. **Analytics**: Inspect live category, priority, status, and monthly publication charts.
6. **Reports & Export**: Save reports locally to `reports/` or download CSV, JSON, TXT, or MD files directly.

---

## Data Storage Explanation

- **Primary Storage (`data/notices.csv`)**: Human-readable tabular CSV persisted on every add, edit, or delete action.
- **Backup Storage (`data/notices.json`)**: Automatically synchronized JSON mirror. If `notices.csv` becomes corrupted or missing, `database.py` transparently recovers from `notices.json`.
- **Demo Data**: On first launch without data files, 40 realistic campus notices are initialized. Use the sidebar **Load Demo Data** button anytime to append missing sample records without overwriting existing entries.

---

## 3–5 Minute Demo Guide

1. Open the **Dashboard** and show Total, Active, Upcoming, Expired counts plus live Warnings.
2. Go to **Add Notice**, enter an invalid date (e.g., `31-02-2026` or expiry earlier than notice date) to demonstrate defensive validation.
3. Correct the dates and click **ADD NOTICE** to show instant save and status calculation.
4. Open **Search & Filter**, search `exam`, and filter by `Category = Examination` or `Status = ACTIVE`.
5. Open **Analytics** to show live Matplotlib charts generated from the dataset.
6. Open **Reports & Export** and download the CSV and Plain-Text report.

---

## Team Information

- **26MVCSMR0251** — Shaik Mohammad Akram
- **26MVCSMR0252** — Shaik Naima Samreen
- **26MVCSMR0253** — Shivakoti Mohan
