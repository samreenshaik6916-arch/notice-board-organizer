"""
utils.py - Validation, Date Parsing, Status Calculation, Search, Filter & Warnings
Notice Board Organizer - Smart Local Notice Management System
"""

from datetime import date, datetime
import re
from typing import Any

DATE_FORMAT = "%d-%m-%Y"

CATEGORIES = [
    "Academic",
    "Examination",
    "Events",
    "Placement",
    "Administration",
    "Holiday",
    "General",
]

PRIORITIES = [
    "Low",
    "Medium",
    "High",
    "Critical",
]

VALID_STATUSES = ("ACTIVE", "UPCOMING", "EXPIRED")

# Disallow ASCII control characters except standard newlines/tabs in descriptions
_INVALID_TITLE_CHARS_RE = re.compile(r"[\x00-\x1f\x7f<>]")
_INVALID_DESC_CHARS_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")
_NOTICE_ID_RE = re.compile(r"^N\d{3,}$")


def parse_date(date_str: Any) -> date | None:
    """Parse a date string strictly in DD-MM-YYYY format. Returns None if invalid."""
    if not isinstance(date_str, str):
        return None
    cleaned = date_str.strip()
    if not re.fullmatch(r"\d{2}-\d{2}-\d{4}", cleaned):
        return None
    try:
        return datetime.strptime(cleaned, DATE_FORMAT).date()
    except ValueError:
        return None


def format_date(date_obj: date) -> str:
    """Format a datetime.date object as DD-MM-YYYY."""
    return date_obj.strftime(DATE_FORMAT)


def calculate_status(
    notice_date_str: str,
    expiry_date_str: str,
    reference_date: date | None = None,
) -> str:
    """
    Automatically calculate notice status based on the current date.

    Rules:
    - If current date < notice_date: UPCOMING
    - If notice_date <= current date <= expiry_date: ACTIVE
    - If current date > expiry_date: EXPIRED
    """
    today = reference_date or date.today()
    notice_dt = parse_date(notice_date_str)
    expiry_dt = parse_date(expiry_date_str)

    if notice_dt is None or expiry_dt is None:
        return "EXPIRED"

    if today < notice_dt:
        return "UPCOMING"
    if today <= expiry_dt:
        return "ACTIVE"
    return "EXPIRED"


def refresh_statuses(
    notices: list[dict[str, Any]],
    reference_date: date | None = None,
) -> list[dict[str, Any]]:
    """Recalculate status for every notice record."""
    ref = reference_date or date.today()
    updated: list[dict[str, Any]] = []
    for item in notices:
        copy_item = dict(item)
        copy_item["Status"] = calculate_status(
            str(copy_item.get("Notice Date", "")),
            str(copy_item.get("Expiry Date", "")),
            reference_date=ref,
        )
        updated.append(copy_item)
    return updated


def generate_next_id(notices: list[dict[str, Any]]) -> str:
    """Generate the next sequential Notice ID (e.g. N001, N002, ...)."""
    max_num = 0
    for notice in notices:
        nid = str(notice.get("Notice ID", "")).strip().upper()
        if nid.startswith("N") and nid[1:].isdigit():
            max_num = max(max_num, int(nid[1:]))
    return f"N{max_num + 1:03d}"


def validate_notice(
    notice_data: dict[str, Any],
    existing_ids: set[str] | None = None,
    is_update: bool = False,
) -> tuple[bool, list[str]]:
    """
    Validate all notice fields defensively.
    Returns (is_valid, list_of_error_messages).
    """
    errors: list[str] = []
    existing = {str(x).strip().upper() for x in (existing_ids or set())}

    notice_id = str(notice_data.get("Notice ID", "")).strip().upper()
    title = str(notice_data.get("Title", "")).strip()
    description = str(notice_data.get("Description", "")).strip()
    category = str(notice_data.get("Category", "")).strip()
    priority = str(notice_data.get("Priority", "")).strip()
    notice_date_str = str(notice_data.get("Notice Date", "")).strip()
    expiry_date_str = str(notice_data.get("Expiry Date", "")).strip()

    # Notice ID checks
    if not notice_id:
        errors.append("Notice ID cannot be blank.")
    elif not _NOTICE_ID_RE.match(notice_id):
        errors.append("Notice ID must follow the format N001, N002, etc.")
    elif not is_update and notice_id in existing:
        errors.append(f"Duplicate Notice ID '{notice_id}' already exists.")

    # Title checks
    if not title:
        errors.append("Title cannot be blank.")
    elif len(title) < 3:
        errors.append("Title must be at least 3 characters long.")
    elif len(title) > 150:
        errors.append("Title cannot exceed 150 characters.")
    elif _INVALID_TITLE_CHARS_RE.search(title):
        errors.append("Title contains invalid characters (<, >, or control characters).")

    # Description checks
    if not description:
        errors.append("Description cannot be blank.")
    elif len(description) < 5:
        errors.append("Description must be at least 5 characters long.")
    elif len(description) > 2000:
        errors.append("Description cannot exceed 2000 characters.")
    elif _INVALID_DESC_CHARS_RE.search(description):
        errors.append("Description contains invalid control characters.")

    # Category & Priority checks
    if category not in CATEGORIES:
        errors.append(
            f"Invalid category '{category}'. Choose from: {', '.join(CATEGORIES)}."
        )

    if priority not in PRIORITIES:
        errors.append(
            f"Invalid priority '{priority}'. Choose from: {', '.join(PRIORITIES)}."
        )

    # Date checks
    parsed_notice_date = parse_date(notice_date_str)
    parsed_expiry_date = parse_date(expiry_date_str)

    if parsed_notice_date is None:
        errors.append("Please enter a valid Notice Date in DD-MM-YYYY format.")

    if parsed_expiry_date is None:
        errors.append("Please enter a valid Expiry Date in DD-MM-YYYY format.")

    if parsed_notice_date is not None and parsed_expiry_date is not None:
        if parsed_expiry_date < parsed_notice_date:
            errors.append("Expiry date cannot be earlier than notice date.")

    return len(errors) == 0, errors


def search_notices(notices: list[dict[str, Any]], keyword: str) -> list[dict[str, Any]]:
    """Search notices by keyword across Title, Description, Category, and Notice ID."""
    query = str(keyword or "").strip().lower()
    if not query:
        return list(notices)

    matched: list[dict[str, Any]] = []
    for notice in notices:
        searchable = " ".join(
            [
                str(notice.get("Notice ID", "")),
                str(notice.get("Title", "")),
                str(notice.get("Description", "")),
                str(notice.get("Category", "")),
            ]
        ).lower()
        if query in searchable:
            matched.append(notice)
    return matched


def filter_notices(
    notices: list[dict[str, Any]],
    category: str = "All",
    priority: str = "All",
    status: str = "All",
    start_date: str | None = None,
    end_date: str | None = None,
) -> list[dict[str, Any]]:
    """Filter notices by category, priority, status, and optional Notice Date range."""
    start_dt = parse_date(start_date) if start_date else None
    end_dt = parse_date(end_date) if end_date else None

    results: list[dict[str, Any]] = []
    for notice in notices:
        if category and category != "All" and notice.get("Category") != category:
            continue
        if priority and priority != "All" and notice.get("Priority") != priority:
            continue
        if status and status != "All" and notice.get("Status") != status:
            continue

        if start_dt or end_dt:
            n_dt = parse_date(str(notice.get("Notice Date", "")))
            if n_dt is None:
                continue
            if start_dt and n_dt < start_dt:
                continue
            if end_dt and n_dt > end_dt:
                continue

        results.append(notice)
    return results


def get_warnings(
    notices: list[dict[str, Any]],
    reference_date: date | None = None,
) -> list[dict[str, Any]]:
    """
    Calculate genuine warning indicators from the live dataset.
    Returns a list of warning dictionaries with level, code, message, and notice_ids.
    """
    today = reference_date or date.today()
    warnings: list[dict[str, Any]] = []

    expired_ids: list[str] = []
    expiring_soon_ids: list[str] = []
    critical_active_ids: list[str] = []
    high_active_ids: list[str] = []
    anomalous_ids: list[str] = []

    for notice in notices:
        nid = str(notice.get("Notice ID", "UNKNOWN"))
        n_dt = parse_date(str(notice.get("Notice Date", "")))
        e_dt = parse_date(str(notice.get("Expiry Date", "")))

        if n_dt is None or e_dt is None or e_dt < n_dt:
            anomalous_ids.append(nid)
            continue

        status = calculate_status(
            str(notice.get("Notice Date", "")),
            str(notice.get("Expiry Date", "")),
            reference_date=today,
        )

        if status == "EXPIRED":
            expired_ids.append(nid)
        elif status == "ACTIVE":
            days_left = (e_dt - today).days
            if 0 <= days_left <= 3:
                expiring_soon_ids.append(nid)

        if status in ("ACTIVE", "UPCOMING"):
            prio = str(notice.get("Priority", ""))
            if prio == "Critical":
                critical_active_ids.append(nid)
            elif prio == "High":
                high_active_ids.append(nid)

    if expiring_soon_ids:
        noun = "notice is" if len(expiring_soon_ids) == 1 else "notices are"
        warnings.append(
            {
                "level": "warning",
                "code": "EXPIRING_SOON",
                "title": "Expiring Soon",
                "message": f"{len(expiring_soon_ids)} {noun} expiring within the next 3 days.",
                "count": len(expiring_soon_ids),
                "notice_ids": expiring_soon_ids,
            }
        )

    if critical_active_ids:
        noun = "notice requires" if len(critical_active_ids) == 1 else "notices require"
        warnings.append(
            {
                "level": "error",
                "code": "CRITICAL_PRIORITY",
                "title": "Critical Notices",
                "message": f"{len(critical_active_ids)} critical-priority {noun} immediate attention.",
                "count": len(critical_active_ids),
                "notice_ids": critical_active_ids,
            }
        )

    if expired_ids:
        noun = "notice is" if len(expired_ids) == 1 else "notices are"
        warnings.append(
            {
                "level": "warning",
                "code": "EXPIRED_NOTICES",
                "title": "Expired Notices",
                "message": f"{len(expired_ids)} {noun} already expired.",
                "count": len(expired_ids),
                "notice_ids": expired_ids,
            }
        )

    if high_active_ids:
        noun = "notice is" if len(high_active_ids) == 1 else "notices are"
        warnings.append(
            {
                "level": "info",
                "code": "HIGH_PRIORITY",
                "title": "High Priority",
                "message": f"{len(high_active_ids)} high-priority {noun} currently active or upcoming.",
                "count": len(high_active_ids),
                "notice_ids": high_active_ids,
            }
        )

    if anomalous_ids:
        warnings.append(
            {
                "level": "error",
                "code": "ANOMALOUS_DATA",
                "title": "Data Anomaly",
                "message": f"{len(anomalous_ids)} notice record(s) contain invalid date ranges.",
                "count": len(anomalous_ids),
                "notice_ids": anomalous_ids,
            }
        )

    return warnings
