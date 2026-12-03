"""
Comprehensive automated tests for Notice Board Organizer.
Covers every scenario listed in Section 29 of the specification.
"""

from datetime import date, timedelta
import json
from pathlib import Path
import sys
import tempfile
import unittest

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

import analytics  # noqa: E402
import database  # noqa: E402
import export  # noqa: E402
import utils  # noqa: E402


class TestNoticeBoardOrganizer(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.base = Path(self.temp_dir.name)
        self.orig_data_dir = database.DATA_DIR
        self.orig_reports_dir = database.REPORTS_DIR
        self.orig_csv = database.CSV_FILE
        self.orig_json = database.JSON_FILE
        self.orig_export_reports = export.REPORTS_DIR

        database.DATA_DIR = self.base / "data"
        database.REPORTS_DIR = self.base / "reports"
        database.CSV_FILE = database.DATA_DIR / "notices.csv"
        database.JSON_FILE = database.DATA_DIR / "notices.json"
        export.REPORTS_DIR = database.REPORTS_DIR

    def tearDown(self) -> None:
        database.DATA_DIR = self.orig_data_dir
        database.REPORTS_DIR = self.orig_reports_dir
        database.CSV_FILE = self.orig_csv
        database.JSON_FILE = self.orig_json
        export.REPORTS_DIR = self.orig_export_reports
        self.temp_dir.cleanup()

    def test_01_status_calculation(self) -> None:
        ref = date(2026, 11, 25)
        self.assertEqual(utils.calculate_status("26-11-2026", "30-11-2026", ref), "UPCOMING")
        self.assertEqual(utils.calculate_status("20-11-2026", "30-11-2026", ref), "ACTIVE")
        self.assertEqual(utils.calculate_status("25-11-2026", "25-11-2026", ref), "ACTIVE")
        self.assertEqual(utils.calculate_status("01-11-2026", "24-11-2026", ref), "EXPIRED")

    def test_02_validation_rules(self) -> None:
        # Blank fields
        ok, errs = utils.validate_notice(
            {
                "Notice ID": "N001",
                "Title": "   ",
                "Description": "",
                "Category": "Academic",
                "Priority": "High",
                "Notice Date": "20-11-2026",
                "Expiry Date": "30-11-2026",
            }
        )
        self.assertFalse(ok)
        self.assertTrue(any("Title" in e for e in errs))
        self.assertTrue(any("Description" in e for e in errs))

        # Invalid date format & impossible date
        ok, errs = utils.validate_notice(
            {
                "Notice ID": "N001",
                "Title": "Valid Title",
                "Description": "Valid description text",
                "Category": "Academic",
                "Priority": "High",
                "Notice Date": "2026-11-20",
                "Expiry Date": "31-02-2026",
            }
        )
        self.assertFalse(ok)
        self.assertTrue(any("DD-MM-YYYY" in e for e in errs))

        # Expiry before notice date
        ok, errs = utils.validate_notice(
            {
                "Notice ID": "N001",
                "Title": "Valid Title",
                "Description": "Valid description text",
                "Category": "Academic",
                "Priority": "High",
                "Notice Date": "25-11-2026",
                "Expiry Date": "20-11-2026",
            }
        )
        self.assertFalse(ok)
        self.assertTrue(any("earlier than notice date" in e.lower() for e in errs))

        # Duplicate Notice ID
        ok, errs = utils.validate_notice(
            {
                "Notice ID": "N001",
                "Title": "Valid Title",
                "Description": "Valid description text",
                "Category": "Academic",
                "Priority": "High",
                "Notice Date": "20-11-2026",
                "Expiry Date": "30-11-2026",
            },
            existing_ids={"N001"},
            is_update=False,
        )
        self.assertFalse(ok)
        self.assertTrue(any("Duplicate" in e for e in errs))

    def test_03_crud_and_persistence(self) -> None:
        # Initialize empty storage cleanly
        database.initialize_storage(load_demo_if_missing=False)
        notices, warn = database.load_notices()
        self.assertEqual(notices, [])
        self.assertIsNone(warn)

        today = date.today()
        d1 = utils.format_date(today)
        d2 = utils.format_date(today + timedelta(days=5))

        # Add valid notice
        ok, created, errs = database.add_notice(
            "Mid Semester Examination",
            "Mid semester examinations will begin from Monday.",
            "Examination",
            "High",
            d1,
            d2,
        )
        self.assertTrue(ok, errs)
        self.assertEqual(created["Notice ID"], "N001")
        self.assertEqual(created["Status"], "ACTIVE")

        # Verify both CSV and JSON persisted
        self.assertTrue(database.CSV_FILE.exists())
        self.assertTrue(database.JSON_FILE.exists())
        json_data = json.loads(database.JSON_FILE.read_text(encoding="utf-8"))
        self.assertEqual(len(json_data), 1)

        # Edit notice to future dates -> status recalculates to UPCOMING
        f1 = utils.format_date(today + timedelta(days=3))
        f2 = utils.format_date(today + timedelta(days=10))
        ok, updated, errs = database.update_notice(
            "N001",
            "Final Semester Examination",
            "Updated schedule for final semester examinations.",
            "Examination",
            "Critical",
            f1,
            f2,
        )
        self.assertTrue(ok, errs)
        self.assertEqual(updated["Status"], "UPCOMING")

        # Simulate restart by loading from disk again
        reloaded, _ = database.load_notices()
        self.assertEqual(reloaded[0]["Title"], "Final Semester Examination")
        self.assertEqual(reloaded[0]["Status"], "UPCOMING")

        # Delete notice
        ok, msg = database.delete_notice("N001")
        self.assertTrue(ok, msg)
        after_del, _ = database.load_notices()
        self.assertEqual(after_del, [])

    def test_04_search_filter_analytics_warnings_export(self) -> None:
        notices, _ = database.load_notices()  # auto-creates 40 sample notices
        self.assertGreaterEqual(len(notices), 30)

        # Search & filter
        exam_hits = utils.search_notices(notices, "exam")
        self.assertTrue(any("Examination" in n["Title"] for n in exam_hits))
        filtered = utils.filter_notices(notices, category="Examination")
        self.assertTrue(all(n["Category"] == "Examination" for n in filtered))

        # Analytics & warnings
        stats = analytics.compute_analytics(notices)
        self.assertEqual(
            stats["total"], stats["active"] + stats["upcoming"] + stats["expired"]
        )
        warnings = utils.get_warnings(notices)
        self.assertGreater(len(warnings), 0)

        # Report generation
        reports = export.generate_report(notices, save_to_disk=True)
        self.assertIn("NOTICE BOARD ORGANIZER", reports["txt"])
        self.assertTrue((database.REPORTS_DIR / "notice_report.csv").exists())
        self.assertTrue((database.REPORTS_DIR / "notice_report.txt").exists())
        self.assertTrue((database.REPORTS_DIR / "notice_report.md").exists())

    def test_05_corrupted_file_recovery(self) -> None:
        database.ensure_directories()
        sample = database.get_sample_notices()[:3]
        database.save_notices(sample)

        # Corrupt primary CSV
        database.CSV_FILE.write_text("bad,header,columns\n1,2,3\n", encoding="utf-8")
        recovered, warn = database.load_notices()
        self.assertEqual(len(recovered), 3)
        self.assertIsNotNone(warn)

        # Corrupt both CSV and JSON -> must initialize empty without crashing
        database.CSV_FILE.write_text("bad,header\n1,2\n", encoding="utf-8")
        database.JSON_FILE.write_text("{not valid json", encoding="utf-8")
        empty_recovered, warn2 = database.load_notices()
        self.assertEqual(empty_recovered, [])
        self.assertIsNotNone(warn2)


if __name__ == "__main__":
    unittest.main()
