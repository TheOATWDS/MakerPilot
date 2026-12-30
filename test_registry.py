"""Run with python -B -m unittest -v test_registry."""
import json
import unittest
from unittest.mock import patch

from tool_executor import TOOLS, execute_tool


def call(name="check_connector", **args):
    return execute_tool(json.dumps({"name": name, "arguments": args}))


class RegistryTest(unittest.TestCase):
    def test_direct(self):
        reply = call(filename="j6.json", mode="direct")
        self.assertIs(reply["success"], True, reply)
        result = reply["result"]
        self.assertEqual(result["design_status"], "FAIL")
        self.assertEqual(result["hardware_status"], "UNKNOWN")
        self.assertCountEqual([e["code"] for e in result["errors"]], ["GRID", "GENDER", "MISSING"])

    def test_wire(self):
        reply = call(filename="j6.json", mode="wire")
        self.assertIs(reply["success"], True, reply)
        self.assertEqual(reply["result"]["errors"], [{"code": "MISSING", "signals": {"3V3": 1}}])

    def test_board_evidence_excludes_module_supply(self):
        result = call(filename="j6.json", mode="wire")["result"]
        board = result["board_evidence"]
        self.assertEqual(board["filename"], "j6.json")
        self.assertIn("J6", board["source"])
        self.assertEqual(board["rows"], [
            ["GND"], ["DIO0"], ["RST"], ["MOSI"], ["MISO"], ["SCK"], ["NSS"]
        ])

    def test_reject_before_reading(self):
        with patch("connector_tool.Path.read_text") as read:
            for args in (dict(filename="../j6.json", mode="direct"),
                         dict(filename="oneway.json", mode="direct"),
                         dict(filename="j6.json", mode="auto"),
                         dict(filename="j6.json"), dict(filename="j6.json", mode="wire", external_3v3=True)):
                with self.subTest(args=args):
                    reply = call(**args)
                    self.assertIs(reply["success"], False)
                    self.assertTrue(reply["error"])
            read.assert_not_called()

    def test_new_tool_without_changing_executor(self):
        def validate(args):
            return {"success": True, "arguments": {"value": int(args["value"])}}

        def double(value):
            return value * 2

        entry = {"validator": validate, "function": double}
        with patch.dict(TOOLS, {"double": entry}):
            self.assertEqual(call("double", value="7"), {"success": True, "result": 14})
