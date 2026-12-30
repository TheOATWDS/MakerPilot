import json
from pathlib import Path
import unittest

from connector import check_connector


class ConnectorTests(unittest.TestCase):
    def setUp(self):
        case = json.loads(Path(__file__).with_name("j6.json").read_text(encoding="utf-8-sig"))
        self.module = case["module"]
        self.a1 = case["board"]
        # Synthetic fixture only. No claim about actual installation.
        self.fixture = dict(self.module, pitch_mm=2.54, rear_to_top="left_right")
        self.socket = dict(gender="female", pitch_mm=2.54,
                           rows=[["DIO0", "MISO"], ["MOSI", "SCK"],
                                 ["NSS", "RST"], ["3V3", "GND"]])

    def test_a1(self):
        r = check_connector(self.module, self.a1)
        self.assertEqual({e["code"] for e in r["errors"]}, {"GRID", "GENDER", "MISSING"})
        self.assertEqual(r["design_status"], "FAIL")

    def test_wire(self):
        r = check_connector(self.module, self.a1, "wire")
        self.assertEqual(r["errors"], [{"code": "MISSING", "signals": {"3V3": 1}}])
        self.a1["external_3v3"] = True
        self.assertEqual(check_connector(self.module, self.a1, "wire")["design_status"], "REVIEW")
        self.assertEqual(check_connector(self.module, self.a1)["design_status"], "FAIL")

    def test_correct_fixture(self):
        r = check_connector(self.fixture, self.socket)
        self.assertEqual(r["design_status"], "PASS")
        self.assertEqual(r["hardware_status"], "UNKNOWN")

    def test_copied_back_view(self):
        self.socket["rows"] = self.module["rows"]
        r = check_connector(self.fixture, self.socket)
        self.assertEqual(len(r["errors"]), 8)
        self.assertIn(dict(code="PIN", row=4, col=1, expected="3V3", actual="GND"), r["errors"])

    def test_unknown(self):
        self.assertEqual(check_connector(self.module, self.socket)["design_status"], "REVIEW")

    def test_wrong_pitch(self):
        self.socket["pitch_mm"] = 2
        self.assertEqual(check_connector(self.fixture, self.socket)["errors"][0]["code"], "PITCH")

    def test_non_radio(self):
        m = dict(rows=[["SDA"], ["GND"]], gender="male", pitch_mm=2, rear_to_top="up_down")
        b = dict(rows=[["GND"], ["SDA"]], gender="female", pitch_mm=2)
        self.assertEqual(check_connector(m, b)["design_status"], "PASS")
        b["rows"] = [[], ["GND"]]
        with self.assertRaises(ValueError):
            check_connector(m, b)
