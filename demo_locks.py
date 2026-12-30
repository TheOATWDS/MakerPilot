"""Compare UART lock policies without writing to the original files."""
from copy import deepcopy
import json
from pathlib import Path

from constraints import compare_design


def load_example(name):
    folder = Path(__file__).resolve().parent / "examples" / "locks"
    return json.loads((folder / name).read_text(encoding="utf-8-sig"))


def run_examples():
    policy = load_example("policy.json")
    original = load_example("original.json")
    swapped = load_example("swapped.json")

    # Replace the whole locked_pins dictionary on a separate policy.
    esp_only = policy.copy()
    esp_only["locked_pins"] = {"ESP_TX": "GPIO1", "ESP_RX": "GPIO2"}
    stm_only = policy.copy()
    stm_only["locked_pins"] = {"STM_TX": "PA9", "STM_RX": "PA10"}

    # These two experiments change nested objects, so use independent copies.
    broken = deepcopy(swapped)
    broken["rows"][0][3] = None
    missing = deepcopy(swapped)
    del missing["pins"]["ESP_TX"]

    ground_open = deepcopy(original)
    ground_open["rows"][2][3] = None

    return {
        "original": compare_design(policy, original, original),
        "swap_esp_only": compare_design(esp_only, original, swapped),
        "swap_stm_only": compare_design(stm_only, original, swapped),
        "wire_open": compare_design(stm_only, original, broken),
        "missing_pin": compare_design(stm_only, original, missing),
        "ground_open": compare_design(policy,original,ground_open),
    }


def main():
    print(f"{'Case':22} {'UART':9} {'Design':9} {'Changes':9} Violations")
    for case, report in run_examples().items():
        uart = report.get("uart_status", "UNKNOWN")
        status = report["design_status"]
        changes = len(report["pin_changes"]) if status != "UNKNOWN" else "-"
        violations = len(report["violations"]) if status != "UNKNOWN" else "-"
        print(f"{case:22} {uart:9} {status:9} {changes!s:9} {violations}")
        for change in report["pin_changes"]:
            flag = "locked" if change["locked"] else "unlocked"
            print(f"  {change['role']}: {change['before']} -> {change['after']} ({flag})")
        for error in report["errors"]:
            print(" ", error)


if __name__ == "__main__":
    main()
