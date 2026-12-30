"""Check the six explicitly mapped terminals on the LinkGuard fixture."""
import argparse
import json
from pathlib import Path
from probe import extract

# Physical test header assignment, independent of firmware roles.
HEADER = {"GPIO1":"J1.1","GPIO2":"J1.2","PA10":"J2.1","PA9":"J2.2"}

def check(rows, config, duplex):
    pins, stm, esp = config
    nets = {}
    for ref, num, _, net in rows:
        k = f"{ref}.{num}"
        if k in nets or (net is not None and not isinstance(net, str)):
            raise ValueError(f"invalid pin {k}")
        nets[k] = (net or "").strip()
    if set(nets) != set(HEADER.values()) | {"J1.3","J2.3"}:
        raise ValueError("unexpected fixture terminals")
    if set(pins.values()) != set(HEADER):
        raise ValueError("unmapped or duplicated GPIO")
    a,b,c,d = [HEADER[pins[k]] for k in ("ESP_TX","STM_RX","STM_TX","ESP_RX")]
    def linked(x,y):
        return bool(nets[x]) and nets[x] == nets[y]
    errors = []
    if linked(a,c):
        errors.append(f"TX_CONFLICT {a} / {c}")
    if not linked(a,b):
        errors.append(f"FORWARD_OPEN {a} -> {b}")
    if duplex and not linked(c,d):
        errors.append(f"RETURN_OPEN {c} -> {d}")
    if not linked("J1.3","J2.3"):
        errors.append("GROUND_OPEN")
    if any(linked(x,g) for x in (a,b,c,d) for g in ("J1.3","J2.3")):
        errors.append("SIGNAL_GROUNDED")
    if stm != esp:
        errors.append(f"BAUD STM={stm} ESP={esp}")
    return errors

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    for name in ("netlist","stm_folder","esp_cpp"):
        parser.add_argument(name,type=Path)
    parser.add_argument("--duplex",action="store_true")
    args = parser.parse_args()
    try:
        faults = check(json.loads(args.netlist.read_text(encoding="utf-8-sig")),
                       extract(args.stm_folder,args.esp_cpp.read_text(encoding="utf-8-sig")),
                       args.duplex)
    except (OSError, ValueError, TypeError, KeyError) as exc:
        print("UNKNOWN",exc)
        raise SystemExit(2)
    print("FAIL" if faults else "PASS", *faults, sep="\n")
    raise SystemExit(int(bool(faults)))
