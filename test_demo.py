"""Exercise the README commands from outside the repository."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


class DemoTest(unittest.TestCase):
    def test_examples(self):
        script = Path(__file__).resolve().with_name("demo_uart.py")
        examples = [
            ("oneway.json", []),
            ("oneway.json --duplex", ["RETURN_OPEN"]),
            ("twoway.json --duplex", []),
            ("twoway.json --esp-baud 9600", ["BAUD"]),
            ("conflict.json --duplex", ["TX_CONFLICT", "FORWARD_OPEN", "RETURN_OPEN"]),
        ]
        with tempfile.TemporaryDirectory() as cwd:
            for args, expected in examples:
                with self.subTest(args=args):
                    output = subprocess.check_output(
                        [sys.executable, "-B", str(script), *args.split()],
                        cwd=cwd, timeout=10,
                    )
                    result = json.loads(output)
                    self.assertEqual(result["hardware_status"], "UNKNOWN")
                    self.assertEqual(result["design_status"], "FAIL" if expected else "PASS")
                    self.assertCountEqual([e.split()[0] for e in result["errors"]], expected)
