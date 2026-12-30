import json
import unittest
from unittest.mock import patch

from context import UartContext


class ContextTests(unittest.TestCase):
    def setUp(self):
        self.ctx = UartContext()
        self.args = dict(filename="twoway.json", duplex=True,
                         stm_baud=115200, esp_baud=115200)
        for key, value in self.args.items():
            self.ctx.confirm(key, value, "用户确认", revision=self.ctx.revision)

    def request(self, **changes):
        text = json.dumps(dict(name="check_uart", arguments=self.args | changes))
        return self.ctx.execute(text)

    def test_inference_and_observation_cannot_grant_consent(self):
        self.ctx.confirm("stm_baud", None, "撤回", revision=4)
        self.ctx.suggest("stm_baud", 115200, "模型推断")
        self.ctx.observe("stm_baud", 115200, "main.c:12")
        with patch("context.execute_tool") as execute:
            self.assertEqual(self.request()["issues"], {"stm_baud": "UNKNOWN"})
            execute.assert_not_called()

    def test_conflict_preserves_sources_and_blocks_read(self):
        self.ctx.observe("stm_baud", 38400, "main.c:12")
        with patch("demo_uart.Path.read_text") as read:
            self.assertEqual(self.request()["issues"], {"stm_baud": "CONFLICT"})
            read.assert_not_called()
        status, records = self.ctx.inspect("stm_baud")
        self.assertEqual(status, "CONFLICT")
        self.assertEqual(records["project"].source, "main.c:12")
        self.assertEqual(records["intent"].value, 115200)
        self.assertEqual(self.ctx.inspect("duplex")[0], "CONFIRMED")

    def test_fresh_approval_exposes_real_baud_mismatch(self):
        revision = self.ctx.revision
        self.ctx.observe("stm_baud", 38400, "main.c:12")
        with self.assertRaises(ValueError):
            self.ctx.confirm("stm_baud", 38400, "旧确认", revision=revision)
        self.ctx.confirm("stm_baud", "38400", "用户复核", revision=5)
        self.assertFalse(self.request(stm_baud=38400, esp_baud=38400)["success"])
        reply = self.request(stm_baud=38400)
        self.assertEqual(reply["revision"], 6)
        self.assertEqual(reply["result"]["errors"], ["BAUD STM=38400 ESP=115200"])
        self.assertEqual(reply["result"]["hardware_status"], "UNKNOWN")
        self.assertEqual(self.ctx.history[2].value, 115200)

    def test_switch_requires_new_context(self):
        with self.assertRaises(ValueError):
            self.ctx.confirm("filename", "oneway.json", "换工程", revision=4)
        self.assertFalse(self.request(filename="oneway.json")["success"])
        self.ctx = UartContext()
        self.ctx.confirm("filename", "oneway.json", "新工程", revision=0)
        self.assertEqual(len(self.request(filename="oneway.json")["issues"]), 3)

    def test_invalid_update_is_atomic(self):
        for field, value, source in [("duplex", 1, "用户"), ("stm_baud", 0, "用户"),
                                     ("esp_baud", 9600, " "), ("unknown", 1, "用户")]:
            with self.assertRaises(ValueError):
                self.ctx.confirm(field, value, source, revision=4)
        self.assertEqual(self.ctx.revision, 4)

    def test_suggestion_cannot_change_direction(self):
        self.ctx.suggest("duplex", False, "模型")
        self.assertFalse(self.request(duplex=False)["success"])
        self.assertEqual(self.request()["result"]["design_status"], "PASS")
