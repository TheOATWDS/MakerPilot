import json
from pathlib import Path
import unittest
from unittest.mock import patch

from constraints import compare_design
from tool_executor import execute_tool


ROOT = Path(__file__).resolve().parent
EXAMPLES = ROOT / "examples" / "locks"


def load(name):
    return json.loads((EXAMPLES / name).read_text(encoding="utf8"))


class RequestLockTest(unittest.TestCase):
    def setUp(self):
        self.facts = load("policy.json")["uart"]

    def request(self, facts, **changes):
        text = json.dumps(dict(name="check_uart", arguments=self.facts | changes))
        return execute_tool(text, confirmed_uart=facts)

    def test_before_read(self):
        with patch("demo_uart.Path.read_text") as read:
            for field, value in dict(filename="oneway.json", duplex=False,
                                     stm_baud=9600, esp_baud=57600).items():
                with self.subTest(field=field):
                    reply = self.request(self.facts, **{field: value})
                    self.assertFalse(reply["success"])
                    self.assertNotIn("result", reply)
                    self.assertEqual(reply["differences"][0]["field"], field)
            read.assert_not_called()

    def test_unknown_and_invalid(self):
        for facts in (None, {}, self.facts | dict(esp_baud=None), self.facts | dict(duplex=1)):
            self.assertFalse(self.request(facts)["success"])

    def test_model_cannot_supply_its_own_policy(self):
        text = json.dumps(dict(name="check_uart", arguments=self.facts, confirmed_uart=self.facts))
        self.assertFalse(execute_tool(text, confirmed_uart={})["success"])

    def test_normalization_and_intentional_mismatch(self):
        self.assertTrue(self.request(self.facts, stm_baud="115200", esp_baud=115200.0)["success"])
        self.facts["stm_baud"] = 9600
        reply = self.request(self.facts)
        self.assertTrue(reply["success"])
        self.assertEqual(reply["result"]["design_status"], "FAIL")


class DesignLockTest(unittest.TestCase):
    def setUp(self):
        self.policy = load("policy.json")
        self.original = load("original.json")
        self.candidate = load("original.json")

    def compare(self):
        return compare_design(self.policy, self.original, self.candidate)

    def test_control(self):
        self.assertEqual(self.original["rows"], load("../../twoway.json"))
        self.assertEqual(self.compare()["design_status"], "PASS")

    def test_rename_and_reorder(self):
        self.candidate["rows"].reverse()
        for row in self.candidate["rows"]:
            row[3] = "new_" + row[3]
        report = self.compare()
        self.assertEqual(report["design_status"], "PASS")
        self.assertEqual(report["connection_changes"], [])

    def test_both_swapped(self):
        self.candidate = load("swapped.json")
        before = json.dumps([self.policy, self.original, self.candidate])
        report = self.compare()
        self.assertEqual(report["uart_status"], "PASS")
        self.assertEqual(report["design_status"], "FAIL")
        self.assertEqual({v["role"] for v in report["violations"]}, {"ESP_TX", "ESP_RX"})
        self.assertEqual(len(report["connection_changes"]), 4)
        self.assertEqual(before, json.dumps([self.policy, self.original, self.candidate]))

    def test_unlock_does_not_disable_electrical_check(self):
        self.policy["locked_pins"] = {"STM_TX": "PA9"}
        self.candidate = load("swapped.json")
        self.assertEqual(self.compare()["design_status"], "PASS")
        self.candidate["rows"] = self.original["rows"]
        self.assertEqual(self.compare()["uart_status"], "FAIL")

    def test_unknown(self):
        for gpio in (None, "GPIO99", "PA10", "GPIO2"):
            self.candidate["pins"]["ESP_TX"] = gpio
            self.assertEqual(self.compare()["design_status"], "UNKNOWN")
        self.candidate = load("original.json")
        self.policy["locked_pins"]["ESP_TX"] = "GPIO2"
        self.assertEqual(self.compare()["design_status"], "UNKNOWN")

    def test_missing_terminal_vs_disconnected(self):
        self.candidate["rows"][0][3] = None
        self.assertEqual(self.compare()["design_status"], "FAIL")
        self.candidate["rows"].pop(0)
        self.assertEqual(self.compare()["design_status"], "UNKNOWN")
