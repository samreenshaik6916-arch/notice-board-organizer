"""
export.py - CSV, JSON, Plain-Text & Markdown Report Generation
Notice Board Organizer - Smart Local Notice Management System
"""

import csv
from datetime import datetime
import io
import json
from typing import Any

from analytics import compute_analytics
from database import FIELDNAMES, REPORTS_DIR, ensure_directories
from utils import refresh_statuses


def generate_csv_report(notices: list[dict[str, Any]]) -> str:
    """Return CSV-formatted string of all notices."""
    refreshed = refresh_statuses(notices)
    output = io.StringIO()
    writer = csv.DictWriter(output, fieldnames=FIELDNAMES)
    writer.writeheader()
    for notice in refreshed:
        writer.writerow({k: notice.get(k, "") for k in FIELDNAMES})
    return output.getvalue()


def generate_json_report(notices: list[dict[str, Any]]) -> str:
    """Return formatted JSON string of all notices."""
    refreshed = refresh_statuses(notices)
    return json.dumps(refreshed, indent=2, ensure_ascii=False)


def generate_text_report(notices: list[dict[str, Any]]) -> str:
    """Return a clean plain-text summary report with stats and all notice records."""
    refreshed = refresh_statuses(notices)
    stats = compute_analytics(refreshed)
    generated_at = datetime.now().strftime("%d-%m-%Y %H:%M:%S")

    lines = [
        "=" * 72,
        "NOTICE BOARD ORGANIZER - SUMMARY REPORT",
        "Smart Local Notice Management System",
        "=" * 72,
        f"Generated Date : {generated_at}",
        "",
        "SUMMARY STATISTICS",
        "-" * 72,
        f"Total Notices    : {stats['total']}",
        f"Active Notices   : {stats['active']}",
        f"Upcoming Notices : {stats['upcoming']}",
        f"Expired Notices  : {stats['expired']}",
        f"Expiring <= 3d   : {stats['expiring_soon']}",
        "",
        "CATEGORY STATISTICS",
        "-" * 72,
    ]
    for cat, count in stats["category_counts"].items():
        lines.append(f"  {cat:<18} : {count}")

    lines.extend(["", "PRIORITY STATISTICS", "-" * 72])
    for prio, count in stats["priority_counts"].items():
        lines.append(f"  {prio:<18} : {count}")

    lines.extend(["", "NOTICE RECORDS", "-" * 72])
    if not refreshed:
        lines.append("No notices currently stored in the system.")
    else:
        for n in refreshed:
            lines.extend(
                [
                    f"[{n.get('Notice ID', '')}] {n.get('Title', '')}",
                    f"  Category    : {n.get('Category', '')} | Priority: {n.get('Priority', '')} | Status: {n.get('Status', '')}",
                    f"  Dates       : {n.get('Notice Date', '')} -> {n.get('Expiry Date', '')}",
                    f"  Description : {n.get('Description', '')}",
                    "",
                ]
            )

    lines.append("=" * 72)
    lines.append("End of Report | Notice Board Organizer")
    return "\n".join(lines)


def generate_markdown_report(notices: list[dict[str, Any]]) -> str:
    """Return a formatted Markdown report of statistics and notice records."""
    refreshed = refresh_statuses(notices)
    stats = compute_analytics(refreshed)
    generated_at = datetime.now().strftime("%d-%m-%Y %H:%M:%S")

    lines = [
        "# Notice Board Organizer — Summary Report",
        "",
        f"**Generated Date:** {generated_at}",
        "",
        "## Overview Metrics",
        "",
        "| Metric | Count |",
        "| --- | ---: |",
        f"| Total Notices | {stats['total']} |",
        f"| Active Notices | {stats['active']} |",
        f"| Upcoming Notices | {stats['upcoming']} |",
        f"| Expired Notices | {stats['expired']} |",
        "",
        "## Category Statistics",
        "",
        "| Category | Notices |",
        "| --- | ---: |",
    ]
    for cat, count in stats["category_counts"].items():
        lines.append(f"| {cat} | {count} |")

    lines.extend(
        [
            "",
            "## Priority Statistics",
            "",
            "| Priority | Notices |",
            "| --- | ---: |",
        ]
    )
    for prio, count in stats["priority_counts"].items():
        lines.append(f"| {prio} | {count} |")

    lines.extend(
        [
            "",
            "## Notice Records",
            "",
            "| ID | Title | Category | Priority | Notice Date | Expiry Date | Status |",
            "| --- | --- | --- | --- | --- | --- | --- |",
        ]
    )
    for n in refreshed:
        title_safe = str(n.get("Title", "")).replace("|", "\\|")
        lines.append(
            f"| {n.get('Notice ID', '')} | {title_safe} | {n.get('Category', '')} | "
            f"{n.get('Priority', '')} | {n.get('Notice Date', '')} | "
            f"{n.get('Expiry Date', '')} | {n.get('Status', '')} |"
        )

    return "\n".join(lines)


def generate_report(
    notices: list[dict[str, Any]],
    save_to_disk: bool = True,
) -> dict[str, str]:
    """
    Generate all report formats (CSV, JSON, TXT, MD) and optionally save to reports/.
    """
    csv_data = generate_csv_report(notices)
    json_data = generate_json_report(notices)
    txt_data = generate_text_report(notices)
    md_data = generate_markdown_report(notices)

    if save_to_disk:
        ensure_directories()
        (REPORTS_DIR / "notice_report.csv").write_text(csv_data, encoding="utf-8")
        (REPORTS_DIR / "notice_report.txt").write_text(txt_data, encoding="utf-8")
        (REPORTS_DIR / "notice_report.md").write_text(md_data, encoding="utf-8")
        (REPORTS_DIR / "notice_report.json").write_text(json_data, encoding="utf-8")

    return {
        "csv": csv_data,
        "json": json_data,
        "txt": txt_data,
        "md": md_data,
    }
