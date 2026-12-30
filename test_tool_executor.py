import unittest

from tool_executor import parse_request, validate_uart_args


class RequestTest(unittest.TestCase):
    def test_bad_request(self):
        for text in ([], "[]", "{", "{}", '{"name":1,"arguments":{}}',
                     '{"name":"check_uart","arguments":[]}'):
            with self.subTest(text=text):
                self.assertFalse(parse_request(text)["success"])

    def test_baud_normalization(self):
        args = dict(filename="twoway.json", duplex=True, stm_baud="115200", esp_baud=115200.0)
        checked = validate_uart_args(args)
        self.assertTrue(checked["success"])
        for key in ("stm_baud", "esp_baud"):
            self.assertIs(type(checked["arguments"][key]), int)
            self.assertEqual(checked["arguments"][key], 115200)
        self.assertEqual(args["stm_baud"], "115200")

    def test_bad_arguments(self):
        args = dict(filename="twoway.json", duplex=True, stm_baud=115200, esp_baud=115200)
        for change in (dict(duplex=1), dict(stm_baud=True), dict(esp_baud=False),
                       dict(esp_baud=0), dict(esp_baud=1.5), dict(extra=1),
                       dict(filename="../twoway.json")):
            with self.subTest(change=change):
                self.assertFalse(validate_uart_args(args | change)["success"])
        del args["filename"]
        self.assertFalse(validate_uart_args(args)["success"])
