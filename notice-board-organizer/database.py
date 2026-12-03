"""
database.py - Local CSV & JSON Persistence Layer and CRUD Operations
Notice Board Organizer - Smart Local Notice Management System
"""

import csv
from datetime import date, timedelta
import json
from pathlib import Path
from typing import Any

from utils import (
    calculate_status,
    format_date,
    generate_next_id,
    parse_date,
    refresh_statuses,
    validate_notice,
)

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
REPORTS_DIR = BASE_DIR / "reports"
CSV_FILE = DATA_DIR / "notices.csv"
JSON_FILE = DATA_DIR / "notices.json"

FIELDNAMES = [
    "Notice ID",
    "Title",
    "Description",
    "Category",
    "Notice Date",
    "Expiry Date",
    "Priority",
    "Status",
]


def ensure_directories() -> None:
    """Create data/ and reports/ directories if they do not exist."""
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)


def get_sample_notices(reference_date: date | None = None) -> list[dict[str, str]]:
    """
    Build 40 realistic campus & administration sample notices spanning all
    categories, priorities, and statuses (ACTIVE, UPCOMING, EXPIRED).
    """
    today = reference_date or date.today()

    def rel(offset_days: int) -> str:
        return format_date(today + timedelta(days=offset_days))

    raw_records = [
        # Examination (Active, Expiring Soon, Upcoming, Expired)
        (
            "Mid Semester Examination",
            "Mid semester examinations for B.Tech and M.Tech programs will begin from Monday in Main Academic Block halls A1-A8.",
            "Examination",
            rel(-5),
            rel(5),
            "High",
        ),
        (
            "End Semester Practical Schedule",
            "Department laboratory practical and viva-voce timetable has been released. Report 20 minutes before your slot with lab records.",
            "Examination",
            rel(-3),
            rel(2),
            "Critical",
        ),
        (
            "Hall Ticket Download Window",
            "Students must download and verify their signed examination admit cards from the student portal before the deadline.",
            "Examination",
            rel(-7),
            rel(1),
            "Critical",
        ),
        (
            "Revaluation & Answer Script Review",
            "Applications for supplementary paper revaluation and photocopy requests are open at the Examination Cell counter.",
            "Examination",
            rel(4),
            rel(18),
            "Medium",
        ),
        (
            "Supplementary Exam Fee Submission",
            "Last date for submitting backlog and supplementary examination registration fees without late penalty.",
            "Examination",
            rel(-22),
            rel(-8),
            "High",
        ),
        (
            "Internal Assessment Marks Verification",
            "Faculty advisors have published internal continuous evaluation scores. Discrepancies must be reported before final locking.",
            "Examination",
            rel(-18),
            rel(-4),
            "Medium",
        ),
        # Academic
        (
            "Spring Semester Course Registration",
            "Online elective and core course registration portal opens for all continuing undergraduate and postgraduate cohorts.",
            "Academic",
            rel(5),
            rel(20),
            "High",
        ),
        (
            "Project Phase-I Synopsis Submission",
            "Final year teams must submit signed two-page capstone project synopses to their respective department coordinators.",
            "Academic",
            rel(-4),
            rel(3),
            "High",
        ),
        (
            "Central Library Extended Study Hours",
            "Central Library reading halls will remain open until 11:30 PM on weekdays and Saturdays throughout the assessment period.",
            "Academic",
            rel(-10),
            rel(14),
            "Low",
        ),
        (
            "Guest Lecture on Edge AI Systems",
            "Department of Computer Science hosts Dr. Kavita Rao for a technical seminar on low-power neural inference in Auditorium B.",
            "Academic",
            rel(2),
            rel(9),
            "Medium",
        ),
        (
            "Attendance Shortage Condonation Notice",
            "Students with 65%-74% attendance due to medical reasons must submit supporting hospital certificates to the Dean Academic office.",
            "Academic",
            rel(-6),
            rel(6),
            "Critical",
        ),
        (
            "Research Paper Writing Workshop",
            "Two-day hands-on LaTeX and IEEE citation formatting workshop for postgraduate scholars and final-year honors students.",
            "Academic",
            rel(10),
            rel(16),
            "Low",
        ),
        (
            "Academic Calendar Orientation Briefing",
            "First-year induction and department curriculum walkthrough completed in Seminar Hall 1.",
            "Academic",
            rel(-35),
            rel(-25),
            "Medium",
        ),
        # Placement
        (
            "Campus Placement Drive: NovaTech",
            "NovaTech Systems is hiring Software Engineer trainees (2027 batch). Eligible CSE, IT, and ECE students must register online.",
            "Placement",
            rel(-2),
            rel(8),
            "Critical",
        ),
        (
            "Resume Review & Mock Interview Clinic",
            "Training & Placement Cell is conducting one-on-one portfolio and DSA mock interviews with alumni mentors.",
            "Placement",
            rel(-1),
            rel(11),
            "High",
        ),
        (
            "Summer Internship Stipend Program",
            "Applications invited for 10-week industrial R&D internships at partner cloud and semiconductor labs.",
            "Placement",
            rel(3),
            rel(24),
            "High",
        ),
        (
            "Aptitude Assessment Readiness Test",
            "Mandatory diagnostic quantitative and verbal reasoning test for pre-final year placement pool students.",
            "Placement",
            rel(-14),
            rel(-2),
            "Medium",
        ),
        (
            "Pre-Placement Talk: FinCore Analytics",
            "Corporate briefing on Data Analyst and Quantitative Developer roles, compensation structure, and selection rounds.",
            "Placement",
            rel(7),
            rel(15),
            "Medium",
        ),
        (
            "LinkedIn & GitHub Portfolio Audit",
            "Career services team will review technical project repositories and documentation standards.",
            "Placement",
            rel(-28),
            rel(-15),
            "Low",
        ),
        # Events
        (
            "Annual TechFest CodeSprint 2026",
            "24-hour campus hackathon and hardware expo at the Innovation Pavilion. Teams of 2 to 4 members may register.",
            "Events",
            rel(-4),
            rel(12),
            "High",
        ),
        (
            "Inter-Departmental Sports Meet",
            "Registrations open for athletics, badminton, chess, and football tournaments at the University Sports Complex.",
            "Events",
            rel(6),
            rel(22),
            "Medium",
        ),
        (
            "Cultural Evening & Music Showcase",
            "Auditions for classical, contemporary band, and theater clubs ahead of the winter cultural gala.",
            "Events",
            rel(1),
            rel(10),
            "Low",
        ),
        (
            "Open Source Contribution Day",
            "Campus developer club workshop covering Git workflows, issue triage, and first pull requests.",
            "Events",
            rel(-16),
            rel(-6),
            "Low",
        ),
        (
            "Robotics Club Drone Demo",
            "Live autonomous quadcopter navigation trial on the central quadrangle lawn at 4:30 PM.",
            "Events",
            rel(-2),
            rel(2),
            "Medium",
        ),
        (
            "Alumni Homecoming Panel",
            "Distinguished graduates share career lessons across product engineering, civil services, and startups.",
            "Events",
            rel(14),
            rel(28),
            "Medium",
        ),
        # Administration
        (
            "Campus ID Card Smart Renewal",
            "Students and staff with damaged or older NFC badges must visit the Admin Block Ground Floor desk for free replacement.",
            "Administration",
            rel(-8),
            rel(10),
            "Medium",
        ),
        (
            "Hostel Wi-Fi Infrastructure Upgrade",
            "Scheduled fiber router maintenance across Hostels B and C from 1:00 AM to 4:00 AM. Brief connectivity drops expected.",
            "Administration",
            rel(-1),
            rel(1),
            "High",
        ),
        (
            "Tuition & Hostel Fee Payment Portal",
            "Even-semester fee payment window via NEFT/UPI challan is active. Retain transaction receipts for verification.",
            "Administration",
            rel(2),
            rel(25),
            "Critical",
        ),
        (
            "Scholarship Document Verification",
            "Merit-cum-means and state scholarship applicants must upload income and bonafide certificates.",
            "Administration",
            rel(-12),
            rel(4),
            "High",
        ),
        (
            "Campus Vehicle Parking Sticker Policy",
            "Two-wheeler and four-wheeler RFID windshield decals are mandatory for entry past Gate 2 starting next month.",
            "Administration",
            rel(-20),
            rel(-5),
            "Medium",
        ),
        (
            "Biometric Attendance System Calibration",
            "Department kiosks will undergo firmware calibration; manual register sign-in remains active during lunch hours.",
            "Administration",
            rel(-30),
            rel(-19),
            "Low",
        ),
        # Holiday
        (
            "Winter Recess & Vacation Schedule",
            "Campus administrative offices operate with skeleton staff while regular classes pause for the winter recess.",
            "Holiday",
            rel(20),
            rel(34),
            "Low",
        ),
        (
            "Founder's Day Campus Holiday",
            "All academic classes and laboratories will remain closed on account of Founder's Day celebrations.",
            "Holiday",
            rel(8),
            rel(9),
            "Low",
        ),
        (
            "Regional Harvest Festival Holiday",
            "University remains closed for the festival holiday; central library will run on Sunday hours.",
            "Holiday",
            rel(-24),
            rel(-23),
            "Low",
        ),
        (
            "Republic Day Preparation Rehearsal",
            "NCC cadets and student volunteers assemble at the parade ground; afternoon classes suspended.",
            "Holiday",
            rel(30),
            rel(31),
            "Medium",
        ),
        # General
        (
            "Annual Blood Donation & Health Camp",
            "Medical Center in association with Red Cross organizes a voluntary blood donation and vision screening camp.",
            "General",
            rel(-2),
            rel(7),
            "Medium",
        ),
        (
            "Lost & Found Desk Inventory",
            "Unclaimed calculators, water bottles, and notebooks found in Lecture Complex can be claimed with valid ID.",
            "General",
            rel(-9),
            rel(15),
            "Low",
        ),
        (
            "Campus Shuttle Bus Revised Timings",
            "Morning shuttle frequency from City Junction to Main Campus increased to every 15 minutes during exam weeks.",
            "General",
            rel(-5),
            rel(19),
            "Medium",
        ),
        (
            "Plastic-Free Green Campus Pledge",
            "Refillable water stations installed outside all academic wings. Single-use plastic bottles discouraged on campus.",
            "General",
            rel(-15),
            rel(30),
            "Low",
        ),
        (
            "Fire Safety & Evacuation Drill",
            "Mandatory safety awareness and mock evacuation exercise for Science Block labs at 11:00 AM.",
            "General",
            rel(-19),
            rel(-10),
            "High",
        ),
    ]

    notices: list[dict[str, str]] = []
    for idx, (title, desc, cat, n_date, e_date, prio) in enumerate(raw_records, start=1):
        nid = f"N{idx:03d}"
        notices.append(
            {
                "Notice ID": nid,
                "Title": title,
                "Description": desc,
                "Category": cat,
                "Notice Date": n_date,
                "Expiry Date": e_date,
                "Priority": prio,
                "Status": calculate_status(n_date, e_date, reference_date=today),
            }
        )
    return notices


def _sanitize_row(raw: dict[str, Any]) -> dict[str, str] | None:
    """Validate and normalize a loaded row; skip rows missing critical keys."""
    if not isinstance(raw, dict):
        return None
    nid = str(raw.get("Notice ID", "")).strip().upper()
    title = str(raw.get("Title", "")).strip()
    desc = str(raw.get("Description", "")).strip()
    cat = str(raw.get("Category", "General")).strip() or "General"
    n_date = str(raw.get("Notice Date", "")).strip()
    e_date = str(raw.get("Expiry Date", "")).strip()
    prio = str(raw.get("Priority", "Medium")).strip() or "Medium"

    if not nid or not title:
        return None
    if parse_date(n_date) is None or parse_date(e_date) is None:
        return None

    return {
        "Notice ID": nid,
        "Title": title,
        "Description": desc,
        "Category": cat,
        "Notice Date": n_date,
        "Expiry Date": e_date,
        "Priority": prio,
        "Status": calculate_status(n_date, e_date),
    }


def save_notices(notices: list[dict[str, Any]]) -> tuple[bool, str | None]:
    """
    Save notices to both primary CSV (data/notices.csv) and backup JSON (data/notices.json).
    Returns (success, error_message).
    """
    ensure_directories()
    normalized = refresh_statuses(notices)

    try:
        with CSV_FILE.open("w", newline="", encoding="utf-8") as csv_fh:
            writer = csv.DictWriter(csv_fh, fieldnames=FIELDNAMES)
            writer.writeheader()
            for item in normalized:
                writer.writerow({k: item.get(k, "") for k in FIELDNAMES})

        with JSON_FILE.open("w", encoding="utf-8") as json_fh:
            json.dump(normalized, json_fh, indent=2, ensure_ascii=False)

        return True, None
    except PermissionError:
        return (
            False,
            "Permission denied while writing notice data files. Check file permissions.",
        )
    except OSError as exc:
        return False, f"File system error while saving notices: {exc}"


def _read_csv_file() -> tuple[list[dict[str, str]] | None, str | None]:
    """Read notices from CSV safely. Returns (rows_or_None, warning_or_error)."""
    if not CSV_FILE.exists():
        return None, "Primary CSV file not found."
    try:
        with CSV_FILE.open("r", newline="", encoding="utf-8") as fh:
            reader = csv.DictReader(fh)
            if reader.fieldnames is None:
                return [], None
            missing_cols = [c for c in FIELDNAMES[:-1] if c not in reader.fieldnames]
            if missing_cols:
                return (
                    None,
                    f"CSV file is missing required columns: {', '.join(missing_cols)}.",
                )
            rows: list[dict[str, str]] = []
            skipped = 0
            for raw in reader:
                clean = _sanitize_row(raw)
                if clean:
                    rows.append(clean)
                else:
                    skipped += 1
            warn = (
                f"Skipped {skipped} corrupted row(s) while reading CSV."
                if skipped
                else None
            )
            return rows, warn
    except (csv.Error, UnicodeDecodeError, OSError) as exc:
        return None, f"CSV file appears corrupted or unreadable ({exc})."


def _read_json_file() -> tuple[list[dict[str, str]] | None, str | None]:
    """Read notices from JSON backup safely."""
    if not JSON_FILE.exists():
        return None, "Backup JSON file not found."
    try:
        content = JSON_FILE.read_text(encoding="utf-8").strip()
        if not content:
            return [], None
        parsed = json.loads(content)
        if not isinstance(parsed, list):
            return None, "Backup JSON root must be a list of notice records."
        rows: list[dict[str, str]] = []
        for raw in parsed:
            clean = _sanitize_row(raw)
            if clean:
                rows.append(clean)
        return rows, None
    except (json.JSONDecodeError, UnicodeDecodeError, OSError) as exc:
        return None, f"Backup JSON file is corrupted ({exc})."


def initialize_storage(load_demo_if_missing: bool = True) -> tuple[list[dict[str, str]], str | None]:
    """
    Ensure storage files exist and are healthy on startup.
    - If neither file exists: create them (with sample data if load_demo_if_missing=True, else empty).
    - If CSV is corrupted: recover automatically from JSON backup if valid, else initialize empty.
    - Never crashes.
    """
    ensure_directories()

    if not CSV_FILE.exists() and not JSON_FILE.exists():
        initial = get_sample_notices() if load_demo_if_missing else []
        ok, err = save_notices(initial)
        if not ok:
            return initial, err
        return initial, None

    csv_rows, csv_msg = _read_csv_file()
    if csv_rows is not None:
        # Ensure JSON backup stays synced
        if not JSON_FILE.exists():
            save_notices(csv_rows)
        return csv_rows, csv_msg

    # CSV missing or corrupted -> try JSON backup
    json_rows, json_msg = _read_json_file()
    if json_rows is not None:
        save_notices(json_rows)
        recovery_note = (
            f"Recovered {len(json_rows)} notice(s) from JSON backup after CSV issue: {csv_msg}"
        )
        return json_rows, recovery_note

    # Both corrupted -> initialize clean empty dataset so app never crashes
    empty_rows: list[dict[str, str]] = []
    save_notices(empty_rows)
    return (
        empty_rows,
        f"Data files were corrupted ({csv_msg} | {json_msg}). Initialized a clean empty dataset.",
    )


def load_notices() -> tuple[list[dict[str, str]], str | None]:
    """Load all notices with refreshed statuses and graceful error handling."""
    notices, warning = initialize_storage(load_demo_if_missing=True)
    return refresh_statuses(notices), warning


def add_notice(
    title: str,
    description: str,
    category: str,
    priority: str,
    notice_date: str,
    expiry_date: str,
    notice_id: str | None = None,
) -> tuple[bool, dict[str, str] | None, list[str]]:
    """Validate and add a new notice, saving to both CSV and JSON."""
    notices, _ = load_notices()
    existing_ids = {str(n.get("Notice ID", "")).upper() for n in notices}
    assigned_id = (notice_id or generate_next_id(notices)).strip().upper()

    candidate = {
        "Notice ID": assigned_id,
        "Title": str(title).strip(),
        "Description": str(description).strip(),
        "Category": str(category).strip(),
        "Notice Date": str(notice_date).strip(),
        "Expiry Date": str(expiry_date).strip(),
        "Priority": str(priority).strip(),
    }

    is_valid, errors = validate_notice(candidate, existing_ids=existing_ids, is_update=False)
    if not is_valid:
        return False, None, errors

    candidate["Status"] = calculate_status(candidate["Notice Date"], candidate["Expiry Date"])
    notices.append(candidate)

    ok, save_err = save_notices(notices)
    if not ok:
        return False, None, [save_err or "Failed to save notice."]

    return True, candidate, []


def update_notice(
    notice_id: str,
    title: str,
    description: str,
    category: str,
    priority: str,
    notice_date: str,
    expiry_date: str,
) -> tuple[bool, dict[str, str] | None, list[str]]:
    """Validate and update an existing notice by Notice ID, recalculating status."""
    notices, _ = load_notices()
    target_id = str(notice_id).strip().upper()
    index = next(
        (i for i, n in enumerate(notices) if str(n.get("Notice ID", "")).upper() == target_id),
        None,
    )
    if index is None:
        return False, None, [f"Notice ID '{target_id}' was not found."]

    existing_ids = {str(n.get("Notice ID", "")).upper() for n in notices}
    updated_record = {
        "Notice ID": target_id,
        "Title": str(title).strip(),
        "Description": str(description).strip(),
        "Category": str(category).strip(),
        "Notice Date": str(notice_date).strip(),
        "Expiry Date": str(expiry_date).strip(),
        "Priority": str(priority).strip(),
    }

    is_valid, errors = validate_notice(updated_record, existing_ids=existing_ids, is_update=True)
    if not is_valid:
        return False, None, errors

    updated_record["Status"] = calculate_status(
        updated_record["Notice Date"], updated_record["Expiry Date"]
    )
    notices[index] = updated_record

    ok, save_err = save_notices(notices)
    if not ok:
        return False, None, [save_err or "Failed to update notice."]

    return True, updated_record, []


def delete_notice(notice_id: str) -> tuple[bool, str]:
    """Delete a notice by Notice ID and persist changes to CSV and JSON."""
    notices, _ = load_notices()
    target_id = str(notice_id).strip().upper()
    remaining = [
        n for n in notices if str(n.get("Notice ID", "")).upper() != target_id
    ]
    if len(remaining) == len(notices):
        return False, f"Notice ID '{target_id}' was not found."

    ok, save_err = save_notices(remaining)
    if not ok:
        return False, save_err or "Failed to delete notice."

    return True, f"Notice {target_id} deleted successfully."


def load_demo_data(overwrite: bool = False) -> tuple[bool, str, int]:
    """
    Load sample demo notices.
    By default (overwrite=False), only adds sample records whose titles/IDs
    do not overwrite existing user data.
    """
    sample = get_sample_notices()
    if overwrite:
        ok, err = save_notices(sample)
        if not ok:
            return False, err or "Failed to load demo dataset.", 0
        return True, f"Loaded {len(sample)} demo notices.", len(sample)

    current, _ = load_notices()
    existing_titles = {str(n.get("Title", "")).strip().lower() for n in current}
    added_count = 0

    for item in sample:
        if item["Title"].strip().lower() in existing_titles:
            continue
        new_item = dict(item)
        existing_ids = {str(n.get("Notice ID", "")).upper() for n in current}
        if new_item["Notice ID"].upper() in existing_ids:
            new_item["Notice ID"] = generate_next_id(current)
        current.append(new_item)
        existing_titles.add(new_item["Title"].strip().lower())
        added_count += 1

    if added_count == 0:
        return True, "All demo notices are already present in the dataset.", 0

    ok, err = save_notices(current)
    if not ok:
        return False, err or "Failed to save demo data.", 0
    return True, f"Added {added_count} demo notice(s) without overwriting existing records.", added_count


def clear_all_notices() -> tuple[bool, str]:
    """Clear all notices (useful for resetting or testing empty state)."""
    ok, err = save_notices([])
    if not ok:
        return False, err or "Failed to clear notices."
    return True, "All notices cleared."
