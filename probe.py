"""Probe the known source layout only. No preprocessing or build inference."""
import re
import sys
from pathlib import Path

def one(source, pattern):
    hits = list(re.finditer(pattern, source, re.M))
    if len(hits) != 1:
        raise ValueError(f"Unknown or ambiguous: {pattern}")
    hit = hits[0]
    print(source.count("\n", 0, hit.start())+1, hit[0].strip())
    return hit[1]

def extract(folder, esp):
    ioc, = folder.glob("*.ioc")
    pins = ioc.read_text(errors="replace")
    main = (folder/"Core/Src/main.c").read_text(errors="replace")
    signals = {}
    for role in ("TX", "RX"):
        signals["STM_"+role] = one(pins, rf"^(P[A-Z]\d+)\.Signal=USART1_{role}[ \t]*$")
        signals["ESP_"+role] = "GPIO"+one(esp, rf"^[ \t]*#define[ \t]+LINK_{role}_GPIO[ \t]+(\d+)[ \t]*(?:/\*.*?\*/)?[ \t]*$")
    a = one(main, r"^[ \t]*huart1\.Init\.BaudRate\s*=\s*(\d+);")
    b = one(esp, r"^[ \t]*#define[ \t]+LINK_BAUD[ \t]+(\d+)[ \t]*$")
    return signals, int(a), int(b)

def inspect(folder, esp):
    _, a, b = extract(folder, esp)
    return a == b

if __name__ == "__main__":
    folder, path = map(Path, sys.argv[1:])
    esp = path.read_text(errors="replace")
    same = inspect(folder, esp)
    print("baud match:", same)
    if not same:
        sys.exit(1)
    changed, count = re.subn(r"(?m)^(#define[ \t]+LINK_BAUD[ \t]+)115200$", r"\g<1>9600", esp)
    if count != 1 or inspect(folder, changed):
        raise RuntimeError("negative control failed")
    print("in-memory 9600 mismatch detected")
