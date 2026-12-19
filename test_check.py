import json
import unittest
from pathlib import Path
from check import check

def fixture(name):
    return json.loads(Path(__file__).with_name(name+".json").read_text(encoding="utf-8-sig"))

PINS = dict(ESP_TX="GPIO1", ESP_RX="GPIO2", STM_TX="PA9", STM_RX="PA10")
CFG = PINS, 115200, 115200

class LinkTest(unittest.TestCase):
    def test_single(self):
        self.assertEqual(check(fixture("oneway"), CFG, False), [])
    def test_missing_return(self):
        self.assertEqual(check(fixture("oneway"), CFG, True), ["RETURN_OPEN J2.2 -> J1.2"])
    def test_pair(self):
        self.assertEqual(check(fixture("twoway"), CFG, True), [])
    def test_conflict(self):
        self.assertIn("TX_CONFLICT J1.1 / J2.2",check(fixture("conflict"), CFG, False))
    def test_rename(self):
        rows = fixture("twoway")
        for row in rows:
            if row[3]=="VISION_TX":
                row[3]="renamed"
        self.assertEqual(check(rows, CFG, True), [])
    def test_baud(self):
        self.assertTrue(check(fixture("twoway"), (PINS,9600,115200), True)[0].startswith("BAUD"))
    def test_unknown(self):
        with self.assertRaises(ValueError):
            check([], CFG, True)
    def test_ground(self):
        rows=fixture("twoway")
        rows[0][3]="GND"
        self.assertIn("SIGNAL_GROUNDED",check(rows,CFG,True))
