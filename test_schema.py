import json
import unittest
from unittest.mock import patch

from tool_executor import TOOLS, execute_tool, get_tool_schemas
from tool_rules import UART_FIELDS


def parameters(name):
    schemas = json.loads(json.dumps(get_tool_schemas()))
    return next(s["function"]["parameters"] for s in schemas if s["function"]["name"] == name)


def uart(filename):
    args = dict(filename=filename, duplex=True, stm_baud="115200", esp_baud=115200)
    return execute_tool(json.dumps({"name": "check_uart", "arguments": args}))


class SchemaTest(unittest.TestCase):
    def test_required(self):
        for name, tool in TOOLS.items():
            schema = parameters(name)
            self.assertFalse(schema["additionalProperties"])
            self.assertEqual(schema["required"], list(schema["properties"]))
            self.assertEqual(schema["properties"], tool["fields"])

    def test_one_change_updates_both(self):
        self.assertTrue(uart("twoway.json")["success"])
        with patch.dict(UART_FIELDS["filename"], enum=["oneway.json"]):
            files = parameters("check_uart")["properties"]["filename"]["enum"]
            self.assertEqual(files, ["oneway.json"])
            self.assertFalse(uart("twoway.json")["success"])
            self.assertTrue(uart("oneway.json")["success"])
        self.assertTrue(uart("twoway.json")["success"])

    def test_export_cannot_grant_access(self):
        for schema in get_tool_schemas():
            params = schema["function"]["parameters"]
            params["properties"]["filename"]["enum"].append("other.json")
        with patch("demo_uart.Path.read_text") as read:
            self.assertFalse(uart("other.json")["success"])
            read.assert_not_called()
        self.assertNotIn("other.json", parameters("check_connector")["properties"]["filename"]["enum"])
