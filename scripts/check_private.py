"""Look for secrets, private data and large files in everything git would publish.

Run: python3 scripts/check_private.py
Extra private words can go in .private-patterns (one regex per line, never committed).
"""
import pathlib
import re
import subprocess
import sys

MAX_BYTES = 25_000_000
PATTERNS = [
    (r"-----BEGIN [A-Z ]*PRIVATE KEY-----", "private key"),
    (r"\b(gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,})", "GitHub token"),
    (r"\bAKIA[0-9A-Z]{16}\b", "AWS key"),
    (r"\bsk-[A-Za-z0-9_-]{20,}", "API key"),
    (r"(?i)\b(api[_-]?key|secret|password|token)\b\s*[:=]\s*[\"'][^\"']{8,}[\"']", "hard-coded secret"),
    (r"(?i)\b[\w.+-]+@(?!users\.noreply\.github\.com)[\w-]+(\.[\w-]+)*\.(com|org|net|in|uk)\b", "email address"),
    (r"/" + r"Users/[a-zA-Z]", "personal file path"),
]


def main() -> int:
    extra = pathlib.Path(".private-patterns")
    patterns = [(re.compile(p), n) for p, n in PATTERNS]
    if extra.exists():
        patterns += [(re.compile(l.strip(), re.I), "private pattern")
                     for l in extra.read_text().splitlines() if l.strip()]
    out = subprocess.run(["git", "ls-files", "-co", "--exclude-standard", "-z"],
                         capture_output=True, text=True, check=True).stdout
    files = [f for f in out.split("\0") if f and pathlib.Path(f).is_file()]
    found = 0
    for name in files:
        raw = pathlib.Path(name).read_bytes()
        if len(raw) > MAX_BYTES:
            print(f"{name}: {len(raw) / 1e6:.1f} MB is too large"); found += 1
        if re.search(r"(^|/)\.env|\.bsp$", name):
            print(f"{name}: should not be committed"); found += 1
        # PDFs and images are checked too: their metadata can carry paths or emails.
        text = raw.decode("utf-8", errors="replace" if b"\0" not in raw[:8000] else "ignore")
        if name == "uv.lock":
            continue
        for i, line in enumerate(text.split("\n"), 1):
            for pat, label in patterns:
                if pat.search(line):
                    print(f"{name}:{i}: {label}"); found += 1
    print(f"{found} problem(s) found" if found else f"ok   {len(files)} files, no secrets, private data or large files")
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main())
