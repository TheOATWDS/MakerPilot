"""Probe the known source layout only. No preprocessing or build inference."""
import re
import sys
from pathlib import Path


# Count potential definitions before accepting a single literal.
BAUD_RULES = {
    "stm_baud": (r"huart1\s*\.\s*Init\s*\.\s*BaudRate\s*=(?!=)",
                 r"huart1\.Init\.BaudRate\s*=\s*([1-9][0-9]*)\s*;"),
    "esp_baud": (r"#\s*(?:define|undef)\s+LINK_BAUD\b",
                 r"#\s*define\s+LINK_BAUD\s+([1-9][0-9]*)"),
}


def parse_literal(text, name, candidate, literal):
    # Keep line numbers. This is a narrow source probe, not a preprocessor.
    text = re.sub(r'/\*.*?\*/|//[^\n]*|"(?:\\.|[^"\\\n])*"',
                  lambda m: '""' if m[0].startswith('"') else " " + "\n" * m[0].count("\n"),
                  text, flags=re.S)
    hits = []
    depth = 0
    for number, line in enumerate(text.splitlines(), 1):
        if re.match(r"^\s*#\s*(if|ifdef|ifndef)\b", line):
            depth += 1
        if re.match(r"^\s*#\s*endif\b", line):
            depth -= 1
        if re.search(candidate, line):
            hits.append((number, re.fullmatch(literal, line.strip()) if depth == 0 else None))
    if len(hits) != 1:
        return None, f"{name}:" + ("ambiguous" if hits else "missing")
    number, found = hits[0]
    source = f"{name}:{number}"
    if not found or "/*" in text or "\\\n" in text or depth != 0:
        return None, source + ":unsupported"
    try:
        return int(found[1]), source
    except ValueError:
        return None, source + ":unsupported"


def parse_baud(text, field, name):
    return parse_literal(text, name, *BAUD_RULES[field])


def require_value(field, reading):
    value, source = reading
    if value is None:
        raise ValueError(source)
    print(source, field, value)
    return value


def one(source, pattern):
    hits = list(re.finditer(pattern, source, re.M))
    if len(hits) != 1:
        raise ValueError(f"Unknown or ambiguous: {pattern}")
    hit = hits[0]
    print(source.count("\n", 0, hit.start())+1, hit[0].strip())
    return hit[1]

def extract(folder, esp):
    ioc, = folder.glob("*.ioc")
    pins = ioc.read_text(encoding="utf-8-sig")
    main = (folder/"Core/Src/main.c").read_text(encoding="utf-8-sig")
    signals = {}
    for role in ("TX", "RX"):
        signals["STM_"+role] = one(pins, rf"^(P[A-Z]\d+)\.Signal=USART1_{role}[ \t]*$")
        macro = f"LINK_{role}_GPIO"
        reading = parse_literal(esp, "ESP", rf"#\s*(?:define|undef)\s+{macro}\b",
                                rf"#\s*define\s+{macro}\s+(0|[1-9][0-9]*)")
        signals["ESP_"+role] = "GPIO" + str(require_value(macro, reading))
    a = require_value("stm_baud", parse_baud(main, "stm_baud", "main.c"))
    b = require_value("esp_baud", parse_baud(esp, "esp_baud", "ESP"))
    return signals, a, b

def inspect(folder, esp):
    _, a, b = extract(folder, esp)
    return a == b

if __name__ == "__main__":
    folder, path = map(Path, sys.argv[1:])
    esp = path.read_text(encoding="utf-8-sig")
    same = inspect(folder, esp)
    print("baud match:", same)
    if not same:
        sys.exit(1)
    changed, count = re.subn(r"(?m)^(#define[ \t]+LINK_BAUD[ \t]+)115200$", r"\g<1>9600", esp)
    if count != 1 or inspect(folder, changed):
        raise RuntimeError("negative control failed")
    print("in-memory 9600 mismatch detected")
