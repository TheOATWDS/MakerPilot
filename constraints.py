"""Read-only checks for the six-terminal UART fixture."""
import argparse
import json
from pathlib import Path

from check import HEADER, check
from tool_rules import UART_FIELDS, validate_args


def compare_request(confirmed, requested):
    """Compare normalized tool arguments to facts supplied by the host."""
    differences = []
    for key, rule in UART_FIELDS.items():
        expected = confirmed.get(key)
        actual = requested[key]
        if expected is None:
            reason = "UNKNOWN"
        else:
            validated = validate_args({key: expected}, {key: rule})
            if not validated["success"]:
                reason = "INVALID_BASELINE"
            elif validated["arguments"][key] != actual:
                reason = "CHANGED"
            else:
                continue
        differences.append(dict(field=key, reason=reason, expected=expected, requested=actual))
    return differences


ROLES = {"ESP_TX": "J1.", "ESP_RX": "J1.", "STM_TX": "J2.", "STM_RX": "J2."}


def inspect_design(design, uart):
    if not isinstance(design, dict):
        raise ValueError("expected design object")
    pins = design.get("pins")
    if not isinstance(pins, dict) or set(pins) != set(ROLES):
        raise ValueError("incomplete firmware pin map")
    for role, prefix in ROLES.items():
        gpio = pins[role]
        if not isinstance(gpio, str) or not HEADER.get(gpio, "").startswith(prefix):
            raise ValueError(f"unmapped GPIO for {role}")
    rows = design.get("rows")
    if not isinstance(rows, list) or any(not isinstance(r, list) or len(r) != 4 for r in rows):
        raise ValueError("invalid terminal table")
    config = pins, uart["stm_baud"], uart["esp_baud"]
    errors = check(rows, config, uart["duplex"])
    nets = {f"{ref}.{num}": (net or "").strip() for ref, num, _, net in rows}
    # Connectivity is identified by endpoints, never by the spelling of a net.
    peers = {pin: sorted(other for other, n in nets.items()
                         if other != pin and net and n == net)
             for pin, net in nets.items()}
    return errors, peers


def compare_design(policy, original, candidate):
    report = dict(design_status="UNKNOWN", hardware_status="UNKNOWN",
                  pin_changes=[], connection_changes=[], violations=[], errors=[])
    try:
        if not all(isinstance(item, dict) for item in (policy, original, candidate)):
            raise ValueError("expected JSON objects")
        if set(policy) != {"uart", "locked_pins"}:
            raise ValueError("expected uart and locked_pins")
        locks = policy["locked_pins"]
        if not isinstance(locks, dict) or not locks or not set(locks) <= set(ROLES):
            raise ValueError("invalid locked roles")
        if not isinstance(policy["uart"], dict):
            raise ValueError("invalid UART baseline")
        validated = validate_args(policy["uart"], UART_FIELDS)
        if not validated["success"]:
            raise ValueError(validated["error"])
        uart = validated["arguments"]
        old_errors, old_peers = inspect_design(original, uart)
        if old_errors:
            raise ValueError(f"baseline failed UART check: {old_errors}")
        for role, gpio in locks.items():
            if original["pins"][role] != gpio:
                raise ValueError(f"baseline disagrees with lock: {role}")
        errors, new_peers = inspect_design(candidate, uart)
    except ValueError as exc:
        report["errors"].append(str(exc))
        return report
    for role, before in original["pins"].items():
        after = candidate["pins"][role]
        if before != after:
            change = dict(role=role, before=before, after=after, locked=role in locks)
            report["pin_changes"].append(change)
            if role in locks:
                report["violations"].append(change)
    for terminal, before in old_peers.items():
        after = new_peers[terminal]
        if before != after:
            report["connection_changes"].append(dict(terminal=terminal, before=before, after=after))
    report["errors"] = errors
    report["uart_status"] = "FAIL" if errors else "PASS"
    report["design_status"] = "FAIL" if errors or report["violations"] else "PASS"
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("policy", "original", "candidate"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    try:
        report = compare_design(*(json.loads(p.read_text(encoding="utf-8-sig"))
                                  for p in (args.policy, args.original, args.candidate)))
    except (OSError, ValueError) as exc:
        report = dict(design_status="UNKNOWN", hardware_status="UNKNOWN", errors=[str(exc)])
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return {"PASS": 0, "FAIL": 1, "UNKNOWN": 2}[report["design_status"]]


if __name__ == "__main__":
    raise SystemExit(main())
