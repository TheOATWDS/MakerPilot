import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import Mock

from baud_report import read_baud
from context import UartContext


class BaudEvidenceTests(unittest.TestCase):
    def test_matching_sources_do_not_imply_consent_or_hardware_pass(self):
        ctx = UartContext()
        ctx.observe("stm_baud", 115200, "main.c:2")
        ctx.observe("esp_baud", 115200, "app_main.cpp:2")
        report = ctx.compare_baud(esp_baud=9600)
        self.assertEqual(report["baud_status"], "MATCH")
        self.assertEqual(report["trial"]["baud_status"], "MISMATCH")
        self.assertEqual(report["hardware_status"], "UNKNOWN")
        self.assertEqual(ctx.inspect("esp_baud")[0], "UNKNOWN")

    def test_missing_read_supersedes_old_observation(self):
        ctx = UartContext()
        ctx.observe("stm_baud", 9600, "main.c:2")
        ctx.observe("esp_baud", 9600, "app_main.cpp:2")
        ctx.observe("esp_baud", None, "app_main.cpp:missing")
        report = ctx.compare_baud()
        self.assertEqual(report["baud_status"], "UNKNOWN")
        self.assertIsNone(report["observed"]["esp_baud"])
        self.assertEqual(report["sources"]["esp_baud"], "app_main.cpp:missing")

    def test_no_consent_or_inference_as_observation(self):
        ctx = UartContext()
        ctx.confirm("stm_baud", 115200, "goal", revision=0)
        ctx.suggest("esp_baud", 115200, "guess")
        report = ctx.compare_baud()
        self.assertEqual(report["baud_status"], "UNKNOWN")
        self.assertEqual(report["observed"], {"stm_baud": None, "esp_baud": None})
        self.assertNotIn("trial", report)

    def test_conflict_and_trial_leave_history_untouched(self):
        ctx = UartContext()
        ctx.confirm("stm_baud", 115200, "goal", revision=0)
        ctx.observe("stm_baud", 38400, "main.c:2")
        ctx.observe("esp_baud", 115200, "app_main.cpp:2")
        before = ctx.history
        report = ctx.compare_baud(stm_baud="115200")
        self.assertEqual(report["conflicting_targets"], {"stm_baud": 115200})
        self.assertEqual(report["baud_status"], "MISMATCH")
        self.assertEqual(report["trial"]["baud_status"], "MATCH")
        self.assertEqual(ctx.history, before)
        self.assertEqual(ctx.inspect("stm_baud")[0], "CONFLICT")
        self.assertFalse(ctx.execute("{}")["success"])

    def test_unknown_can_be_simulated_without_backfill(self):
        ctx = UartContext()
        ctx.observe("esp_baud", 9600, "app_main.cpp:2")
        report = ctx.compare_baud(stm_baud=9600)
        self.assertEqual(report["trial"]["baud_status"], "MATCH")
        self.assertEqual(ctx.compare_baud()["baud_status"], "UNKNOWN")
        self.assertEqual(ctx.revision, 1)

    def test_invalid_assumptions(self):
        ctx = UartContext()
        for args in (dict(duplex=True), dict(esp_baud=True), dict(stm_baud=0),
                     dict(esp_baud=None), dict(filename="twoway.json")):
            with self.subTest(args=args), self.assertRaises(ValueError):
                ctx.compare_baud(**args)
        self.assertEqual(ctx.history, ())

    def test_unsupported_sources_keep_unknown(self):
        path = Mock()
        path.name = "app_main.cpp"
        define = "#define LINK_BAUD 9600"
        for text in ("", define + "\n" + define, "#if 0\n" + define + "\n#endif",
                     define + "\n#undef LINK_BAUD", "#define LINK_BAUD OTHER",
                     "/*\n" + define + "\n*/"):
            path.read_text.return_value = text
            with self.subTest(text=text):
                self.assertIsNone(read_baud(path, "esp_baud")[0])

    def test_line_and_comments(self):
        path = Mock()
        path.name = "main.c"
        path.read_text.return_value = ("/*\nhuart1.Init.BaudRate = 9600;\n*/\n"
                                      "huart1.Init.BaudRate = 38400; // demo")
        self.assertEqual(read_baud(path, "stm_baud"), (38400, "main.c:4"))

    def test_cli_exit_uses_observed_even_when_trial_matches(self):
        root = Path(__file__).resolve().parent
        for filename, code in (("main.c", 1), ("absent.c", 2)):
            run = subprocess.run(
                [sys.executable, "-B", "baud_report.py", "examples/baud/" + filename,
                 "examples/baud/app_main.cpp", "--try-stm", "115200"],
                cwd=root, capture_output=True, text=True)
            self.assertEqual(run.returncode, code, run.stderr)
            result = json.loads(run.stdout)
            self.assertEqual(result["observed"]["esp_baud"], 115200)
            self.assertEqual(result["trial"]["baud_status"], "MATCH")
            self.assertEqual(result["hardware_status"], "UNKNOWN")

    def test_trial_cannot_grant_consent(self):
        ctx = UartContext()

        ctx.confirm("filename", "twoway.json", "用户确认",
                    revision=ctx.revision)

        ctx.confirm("duplex", True, "用户确认",
                    revision=ctx.revision)

        ctx.confirm("esp_baud", 115200, "用户确认",
                    revision=ctx.revision)

        ctx.observe("esp_baud", 115200, "app_main.cpp:2")

        report = ctx.compare_baud(stm_baud=115200)

        request = json.dumps({
            "name": "check_uart",
            "arguments": {
                "filename": "twoway.json",
                "duplex": True,
                "stm_baud": 115200,
                "esp_baud": 115200
            }
        })

        reply = ctx.execute(request)

        self.assertEqual(report["trial"]["baud_status"], "MATCH")
        self.assertFalse(reply["success"])
        self.assertEqual(reply["issues"]["stm_baud"], "UNKNOWN")


class ProjectCheckTests(unittest.TestCase):
    def test_export_with_source_variants(self):
        root = Path(__file__).resolve().parent
        with TemporaryDirectory() as tmp:
            folder = Path(tmp)
            (folder / "Core/Src").mkdir(parents=True)
            (folder / "demo.ioc").write_text("PA9.Signal=USART1_TX\nPA10.Signal=USART1_RX\n")
            stm = folder / "Core/Src/main.c"
            stm.write_text("huart1.Init.BaudRate = 115200;\n")
            esp = folder / "app_main.cpp"
            pins = "#define LINK_TX_GPIO 1\n#define LINK_RX_GPIO 2\n"
            for source, code, expected in (
                (pins + "#define LINK_BAUD 115200 // current", 0, "PASS"),
                (pins + "#define LINK_BAUD 38400", 1, "BAUD STM=115200 ESP=38400"),
                (pins + "/*\n#define LINK_BAUD 115200\n*/\n#define LINK_BAUD OTHER", 2, "UNKNOWN"),
                (pins + "#if 0\n#define LINK_BAUD 115200\n#endif", 2, "UNKNOWN"),
                ("#if 0\n#define LINK_TX_GPIO 1\n#endif\n#define LINK_RX_GPIO 2\n"
                 "#define LINK_BAUD 115200", 2, "UNKNOWN ESP:2:unsupported"),
            ):
                with self.subTest(source=source):
                    esp.write_text(source)
                    run = subprocess.run(
                        [sys.executable, "-B", "check.py", "twoway.json", folder, esp, "--duplex"],
                        cwd=root, capture_output=True, text=True)
                    self.assertEqual(run.returncode, code, run.stdout + run.stderr)
                    self.assertIn(expected, run.stdout)
