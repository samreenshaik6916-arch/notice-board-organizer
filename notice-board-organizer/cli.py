"""
cli.py - Interactive Terminal Interface for Notice Board Organizer
Preserves standalone terminal compatibility using the shared core Python modules.

Run with:
    python cli.py
"""

from analytics import compute_analytics
from database import (
    add_notice,
    delete_notice,
    load_demo_data,
    load_notices,
    update_notice,
)
from export import generate_report
from utils import (
    CATEGORIES,
    PRIORITIES,
    filter_notices,
    get_warnings,
    search_notices,
)


def print_notices(notices: list[dict]) -> None:
    if not notices:
        print("\nNo notices found.\n")
        return
    print("\n" + "-" * 96)
    print(f"{'ID':<6} {'Title':<32} {'Category':<15} {'Priority':<10} {'Notice':<11} {'Expiry':<11} {'Status'}")
    print("-" * 96)
    for n in notices:
        title = str(n.get("Title", ""))[:30]
        print(
            f"{n.get('Notice ID', ''):<6} {title:<32} {n.get('Category', ''):<15} "
            f"{n.get('Priority', ''):<10} {n.get('Notice Date', ''):<11} "
            f"{n.get('Expiry Date', ''):<11} {n.get('Status', '')}"
        )
    print("-" * 96 + "\n")


def main() -> None:
    while True:
        print("\n=== NOTICE BOARD ORGANIZER (TERMINAL MODE) ===")
        print("1. View Dashboard & Warnings")
        print("2. Add New Notice")
        print("3. View All Notices")
        print("4. Search & Filter Notices")
        print("5. Edit Notice")
        print("6. Delete Notice")
        print("7. Generate & Save Reports")
        print("8. Load Demo Data")
        print("9. Exit")

        choice = input("Enter choice (1-9): ").strip()
        notices, warn = load_notices()
        if warn:
            print(f"[Notice] {warn}")

        if choice == "1":
            stats = compute_analytics(notices)
            print(
                f"\nTotal: {stats['total']} | Active: {stats['active']} | "
                f"Upcoming: {stats['upcoming']} | Expired: {stats['expired']}"
            )
            for w in get_warnings(notices):
                print(f"[{w['title'].upper()}] {w['message']}")
        elif choice == "2":
            title = input("Title: ")
            desc = input("Description: ")
            print("Categories:", ", ".join(CATEGORIES))
            cat = input("Category: ")
            print("Priorities:", ", ".join(PRIORITIES))
            prio = input("Priority: ")
            n_date = input("Notice Date (DD-MM-YYYY): ")
            e_date = input("Expiry Date (DD-MM-YYYY): ")
            ok, created, errs = add_notice(title, desc, cat, prio, n_date, e_date)
            if ok and created:
                print(f"Notice added successfully: {created['Notice ID']} ({created['Status']})")
            else:
                for e in errs:
                    print(f"Error: {e}")
        elif choice == "3":
            print_notices(notices)
        elif choice == "4":
            kw = input("Keyword (blank for all): ")
            cat = input("Category (or All): ") or "All"
            status = input("Status (ACTIVE/UPCOMING/EXPIRED or All): ") or "All"
            res = filter_notices(search_notices(notices, kw), category=cat, status=status)
            print_notices(res)
        elif choice == "5":
            nid = input("Enter Notice ID to edit: ").strip().upper()
            title = input("New Title: ")
            desc = input("New Description: ")
            cat = input("New Category: ")
            prio = input("New Priority: ")
            n_date = input("New Notice Date (DD-MM-YYYY): ")
            e_date = input("New Expiry Date (DD-MM-YYYY): ")
            ok, updated, errs = update_notice(nid, title, desc, cat, prio, n_date, e_date)
            if ok and updated:
                print(f"Updated {updated['Notice ID']} ({updated['Status']}).")
            else:
                for e in errs:
                    print(f"Error: {e}")
        elif choice == "6":
            nid = input("Enter Notice ID to delete: ").strip().upper()
            confirm = input(f"Type YES to delete {nid}: ").strip()
            if confirm == "YES":
                ok, msg = delete_notice(nid)
                print(msg)
            else:
                print("Deletion cancelled.")
        elif choice == "7":
            generate_report(notices, save_to_disk=True)
            print("Reports saved to reports/ folder.")
        elif choice == "8":
            ok, msg, _ = load_demo_data(overwrite=False)
            print(msg)
        elif choice == "9":
            print("Goodbye.")
            break
        else:
            print("Invalid option. Please choose 1-9.")


if __name__ == "__main__":
    main()
