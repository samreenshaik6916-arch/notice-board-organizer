"""
bridge.py - JSON CLI Bridge connecting the Express API to the Python Core Engine
"""

import json
import sys

from analytics import compute_analytics
from database import (
    add_notice,
    clear_all_notices,
    delete_notice,
    load_demo_data,
    load_notices,
    update_notice,
)
from export import generate_report
from utils import CATEGORIES, PRIORITIES, filter_notices, get_warnings, search_notices


def main() -> None:
    if len(sys.argv) < 2:
        print(json.dumps({"ok": False, "error": "Missing action"}))
        return

    action = sys.argv[1]
    raw_input = sys.stdin.read().strip()
    payload = json.loads(raw_input) if raw_input else {}

    if action == "state":
        notices, warn = load_notices()
        stats = compute_analytics(notices)
        warnings = get_warnings(notices)
        print(
            json.dumps(
                {
                    "ok": True,
                    "notices": notices,
                    "analytics": stats,
                    "warnings": warnings,
                    "storageWarning": warn,
                    "categories": CATEGORIES,
                    "priorities": PRIORITIES,
                }
            )
        )
    elif action == "add":
        ok, created, errors = add_notice(
            title=payload.get("title", ""),
            description=payload.get("description", ""),
            category=payload.get("category", ""),
            priority=payload.get("priority", ""),
            notice_date=payload.get("noticeDate", ""),
            expiry_date=payload.get("expiryDate", ""),
            notice_id=payload.get("noticeId") or None,
        )
        print(json.dumps({"ok": ok, "notice": created, "errors": errors}))
    elif action == "update":
        ok, updated, errors = update_notice(
            notice_id=payload.get("noticeId", ""),
            title=payload.get("title", ""),
            description=payload.get("description", ""),
            category=payload.get("category", ""),
            priority=payload.get("priority", ""),
            notice_date=payload.get("noticeDate", ""),
            expiry_date=payload.get("expiryDate", ""),
        )
        print(json.dumps({"ok": ok, "notice": updated, "errors": errors}))
    elif action == "delete":
        ok, message = delete_notice(payload.get("noticeId", ""))
        print(json.dumps({"ok": ok, "message": message}))
    elif action == "search":
        notices, _ = load_notices()
        searched = search_notices(notices, payload.get("keyword", ""))
        filtered = filter_notices(
            searched,
            category=payload.get("category", "All"),
            priority=payload.get("priority", "All"),
            status=payload.get("status", "All"),
            start_date=payload.get("startDate") or None,
            end_date=payload.get("endDate") or None,
        )
        print(json.dumps({"ok": True, "notices": filtered}))
    elif action == "load_demo":
        ok, message, added = load_demo_data(overwrite=bool(payload.get("overwrite", False)))
        print(json.dumps({"ok": ok, "message": message, "added": added}))
    elif action == "clear":
        ok, message = clear_all_notices()
        print(json.dumps({"ok": ok, "message": message}))
    elif action == "reports":
        notices, _ = load_notices()
        save_to_disk = bool(payload.get("save", True))
        reports = generate_report(notices, save_to_disk=save_to_disk)
        print(json.dumps({"ok": True, "reports": reports}))
    else:
        print(json.dumps({"ok": False, "error": f"Unknown action: {action}"}))


if __name__ == "__main__":
    main()
