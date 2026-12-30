"""Compare UART baud literals in two source files. No builds or writes."""
import argparse
import json
from pathlib import Path

from context import UartContext
from probe import BAUD_RULES, parse_baud


def read_baud(path, field):
    try:
        text = path.read_text(encoding="utf-8-sig")
    except (OSError, UnicodeError):
        return None, f"{path.name}:unreadable"
    return parse_baud(text, field, path.name)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stm_main", type=Path)
    parser.add_argument("esp_cpp", type=Path)
    parser.add_argument("--try-stm", dest="stm_baud")
    parser.add_argument("--try-esp", dest="esp_baud")
    args = parser.parse_args()
    ctx = UartContext()
    for field, path in (("stm_baud", args.stm_main), ("esp_baud", args.esp_cpp)):
        ctx.observe(field, *read_baud(path, field))
    trial = {k: vars(args)[k] for k in BAUD_RULES if vars(args)[k] is not None}
    try:
        report = ctx.compare_baud(**trial)
    except ValueError as exc:
        parser.error(str(exc))
    print(json.dumps(report, indent=2))
    return {"MATCH": 0, "MISMATCH": 1, "UNKNOWN": 2}[report["baud_status"]]


if __name__ == "__main__":
    raise SystemExit(main())
