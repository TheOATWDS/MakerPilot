"""Compare a module pin table with a carrier, without inferring orientation."""
import argparse
from collections import Counter
import json
import math
from pathlib import Path


def grid(side):
    rows = side["rows"]
    if not isinstance(rows, list) or not rows:
        raise ValueError("Expected a nonempty list of rows")
    for row in rows:
        if not isinstance(row, list) or not row or len(row) != len(rows[0]):
            raise ValueError("Expected a rectangular pin grid")
        if any(not isinstance(pin, str) or not pin.strip() for pin in row):
            raise ValueError("Invalid signal name")
    return rows


def check_connector(module, board, mode="direct"):
    """Module viewed from rear, carrier from top. Uniform rectangular grids only."""
    if mode not in ("direct", "wire"):
        raise ValueError("Invalid mode")
    rear, top = grid(module), grid(board)
    errors, review = [], []
    required = Counter(p for row in rear for p in row)
    available = Counter(p for row in top for p in row)
    if mode == "wire" and board.get("external_3v3") is True:
        available["3V3"] += 1
    missing = required - available
    if missing:
        errors.append({"code": "MISSING", "signals": dict(missing)})
    if mode == "wire":
        review.append("VERIFY_CABLE_AND_EXTERNAL_SUPPLY")
    else:
        genders = [s.get("gender") for s in (module, board)]
        if any(g not in ("male", "female") for g in genders):
            review.append("VERIFY_GENDER")
        elif genders[0] == genders[1]:
            errors.append({"code": "GENDER", "actual": genders})
        pitch = [s.get("pitch_mm") for s in (module, board)]
        if any(type(v) not in (int, float) or not math.isfinite(v) or v <= 0 for v in pitch):
            review.append("VERIFY_PITCH")
        elif not math.isclose(*pitch, abs_tol=0.001):
            errors.append({"code": "PITCH", "module_board_mm": pitch})
        flip = module.get("rear_to_top")
        if flip not in ("left_right", "up_down"):
            review.append("VERIFY_ORIENTATION")
        shape = [len(rear), len(rear[0])]
        actual = [len(top), len(top[0])]
        if shape != actual:
            errors.append({"code": "GRID", "expected": shape, "actual": actual})
        elif flip in ("left_right", "up_down"):
            expected = [row[::-1] for row in rear] if flip == "left_right" else rear[::-1]
            for i, row in enumerate(expected, 1):
                for j, signal in enumerate(row, 1):
                    net = top[i-1][j-1]
                    if signal != net:
                        errors.append({"code": "PIN", "row": i, "col": j,
                                       "expected": signal, "actual": net})
    return {"design_status": "FAIL" if errors else "REVIEW" if review else "PASS",
            "hardware_status": "UNKNOWN", "errors": errors, "review": review}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("case", type=Path)
    parser.add_argument("--mode", choices=["direct", "wire"], default="direct")
    parser.add_argument("--external-3v3", action="store_true", help="Declare a separate 3.3 V supply for wiring")
    args = parser.parse_args()
    if args.external_3v3 and args.mode != "wire":
        parser.error("External supply option requires --mode wire")
    try:
        data = json.loads(args.case.read_text(encoding="utf-8-sig"))
        result = check_connector(data["module"], dict(data["board"], external_3v3=args.external_3v3), args.mode)
    except (OSError, TypeError, KeyError, ValueError, OverflowError) as exc:
        parser.error(str(exc))
    print(json.dumps(result, indent=2))
    raise SystemExit({"PASS": 0, "FAIL": 1, "REVIEW": 3}[result["design_status"]])
