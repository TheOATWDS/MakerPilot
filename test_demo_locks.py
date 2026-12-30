import unittest

from demo_locks import run_examples


class DemoLockTest(unittest.TestCase):
    def test_ground_open_changes_connections_only(self):
        reports = run_examples()
        self.assertEqual(reports["original"]["design_status"], "PASS")
        report = reports["ground_open"]
        self.assertEqual(report["design_status"], "FAIL")
        self.assertEqual(report["errors"], ["GROUND_OPEN"])
        self.assertEqual(report["violations"], [])
        self.assertEqual(report["pin_changes"], [])
        self.assertCountEqual(report["connection_changes"], [
            {"terminal": "J1.3", "before": ["J2.3"], "after": []},
            {"terminal": "J2.3", "before": ["J1.3"], "after": []},
        ])

    def test_independent_examples(self):
        reports = run_examples()
        locked = reports["swap_esp_only"]
        free = reports["swap_stm_only"]
        self.assertEqual(locked["connection_changes"], free["connection_changes"])
        self.assertEqual(len(locked["violations"]), 2)
        self.assertEqual(len(free["pin_changes"]), 2)
        self.assertEqual(free["violations"], [])
        self.assertEqual(free["design_status"], "PASS")
        self.assertEqual(reports["wire_open"]["uart_status"], "FAIL")
        self.assertEqual(reports["missing_pin"]["design_status"], "UNKNOWN")
        self.assertTrue(all(r["hardware_status"] == "UNKNOWN" for r in reports.values()))
