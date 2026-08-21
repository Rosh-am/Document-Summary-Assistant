import re

PATTERNS = [
    ("API key", re.compile(r"\b(?:sk-[A-Za-z0-9_-]{16,}|AIza[0-9A-Za-z_-]{20,})\b")),
    ("OAuth secret", re.compile(r"\bGOCSPX-[A-Za-z0-9_-]{10,}\b|\bclient[_ -]?secret\s+(?:GOCSPX-)?[A-Za-z0-9_-]{10,}", re.I)),
    ("Secret/token", re.compile(r"\b(?:client[_ -]?secret|access[_ -]?token|refresh[_ -]?token|api[_ -]?key|password)\s*[:=]\s*[^\s,;]{6,}", re.I)),
    ("Private key", re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----")),
    ("Email", re.compile(r"\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b", re.I)),
]


def redact_sensitive(text: str):
    found = []
    output = text
    for label, pattern in PATTERNS:
        matches = list(pattern.finditer(output))
        if matches:
            found.extend([label] * len(matches))
            output = pattern.sub(lambda m: f"[{label.upper()} MASKED]", output)
    return {"text": output, "count": len(found), "types": sorted(set(found))}
