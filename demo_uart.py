"""离线教学示例。网表来自 EDA，引脚和速率为演示参数。"""
import argparse
import json
from pathlib import Path

from check import check


def check_uart(filename, duplex, stm_baud, esp_baud):
    pins = {"ESP_TX": "GPIO1", "ESP_RX": "GPIO2", "STM_TX": "PA9", "STM_RX": "PA10"}
    path = Path(__file__).with_name(filename)
    rows = json.loads(path.read_text(encoding="utf-8-sig"))

    try:
        errors = check(rows, (pins, stm_baud, esp_baud), duplex)
    except ValueError as e:
        return {
            "design_status": "REVIEW",
            "errors": [str(e)],
            "hardware_status": "UNKNOWN"
        }

    return {
        "netlist": filename,
        "duplex": duplex,
        "stm_baud": stm_baud,
        "esp_baud": esp_baud,
        "design_status": "FAIL" if errors else "PASS",
        "errors": errors,
        "hardware_status": "UNKNOWN",
    }


def main():
    parser = argparse.ArgumentParser(description="LinkGuard offline UART demo")
    parser.add_argument("filename", choices=["oneway.json", "twoway.json", "conflict.json"])
    parser.add_argument("--duplex", action="store_true")
    parser.add_argument("--stm-baud", type=int, default=115200)
    parser.add_argument("--esp-baud", type=int, default=115200)
    args = parser.parse_args()

    result = check_uart(args.filename, args.duplex, args.stm_baud, args.esp_baud)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
