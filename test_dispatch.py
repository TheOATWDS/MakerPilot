"""UART dispatch contract, included in unittest discovery."""
import json
import unittest
from unittest.mock import patch

from tool_executor import execute_tool


def request(name="check_uart", **changes):
    args = dict(filename="oneway.json", duplex=False, stm_baud="115200", esp_baud=115200.0)
    return json.dumps({"name": name, "arguments": args | changes})


class ExecutorTest(unittest.TestCase):
    def call(self, text):
        reply = execute_tool(text)
        self.assertIsInstance(reply, dict, "execute_tool must return a dict")
        json.dumps(reply, allow_nan=False)
        return reply

    def test_1_oneway(self):
        reply = self.call(request())
        self.assertIs(reply["success"], True)
        result = reply["result"]
        self.assertEqual(result["design_status"], "PASS")
        self.assertEqual(result["hardware_status"], "UNKNOWN")
        self.assertEqual(result["errors"], [])
        for key in ("stm_baud", "esp_baud"):
            self.assertIs(type(result[key]), int)

    def test_2_missing_return_wire(self):
        reply = self.call(request(duplex=True))
        self.assertIs(reply["success"], True)
        self.assertEqual(reply["result"]["design_status"], "FAIL")
        self.assertEqual(reply["result"]["errors"], ["RETURN_OPEN J2.2 -> J1.2"])
        self.assertEqual(reply["result"]["hardware_status"], "UNKNOWN")

    def test_3_reject_before_call(self):
        with patch("demo_uart.Path.read_text", side_effect=AssertionError("unexpected read")) as read:
            for text in ("[]", "{", request("unknown"), request(filename="../oneway.json"),
                         request(stm_baud=True), request(duplex="false")):
                with self.subTest(text=text):
                    reply = self.call(text)
                    self.assertIs(reply["success"], False)
                    self.assertTrue(reply["error"])
                    self.assertNotIn("result", reply)
            read.assert_not_called()

    def test_4_missing_file(self):
        with patch("demo_uart.Path.read_text", side_effect=FileNotFoundError):
            reply = self.call(request())
        self.assertIs(reply["success"], False)
        self.assertTrue(reply["error"])
        self.assertNotIn("result", reply)

    def test_5_incomplete_netlist(self):
        with patch("demo_uart.Path.read_text", return_value="[]"):
            reply = self.call(request())
        self.assertIs(reply["success"], True)
        self.assertEqual(reply["result"]["design_status"], "REVIEW")
        self.assertTrue(reply["result"]["errors"])
        self.assertEqual(reply["result"]["hardware_status"], "UNKNOWN")
