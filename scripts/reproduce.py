"""One command that rebuilds every number, table and figure, and the paper: uv run python scripts/reproduce.py

About 10 to 20 minutes. Stops at the first step that breaks. At the end it compares the new results with the committed ones.
"""
import json
import shutil
import subprocess
import sys
import time

from shadows.ephem import ROOT

STEPS = [["scripts/fetch_ephemeris.py"], ["-m", "pytest", "-q"], ["scripts/validate.py"], ["scripts/validate_calendar.py"], ["scripts/blind_test.py"],
         ["scripts/investigate.py"], ["scripts/independent_check.py"], ["scripts/paper_numbers.py"], ["scripts/figures.py"]]
EXPECTED_FAIL = {"scripts/validate.py": "known failures before 500 CE, see VALIDATION.md"}


def differences(a, b, where=""):
    """Every place where two results differ by more than rounding."""
    if isinstance(a, dict) and isinstance(b, dict):
        return [d for k in sorted(set(a) | set(b)) for d in differences(a.get(k), b.get(k), f"{where}/{k}")]
    if isinstance(a, list) and isinstance(b, list) and len(a) == len(b):
        return [d for i, (x, y) in enumerate(zip(a, b)) for d in differences(x, y, f"{where}[{i}]")]
    if isinstance(a, (int, float)) and isinstance(b, (int, float)):
        return [] if abs(a - b) <= 1e-4 + 1e-4 * max(abs(a), abs(b)) else [f"{where}: {a} -> {b}"]
    return [] if a == b else [f"{where}: {a} -> {b}"]


def main():
    before = {p.name: json.loads(p.read_text()) for p in (ROOT / "results").glob("*.json")}
    for step in STEPS:
        t = time.time()
        print(">>", *step, flush=True)
        code = subprocess.run([sys.executable, *step], cwd=ROOT, stdout=subprocess.DEVNULL).returncode
        note = EXPECTED_FAIL.get(step[0])
        print(f"   {time.time() - t:.0f} s", f"exit {code}" + (f" ({note})" if code and note else ""), flush=True)
        if code and not note:
            return code
    if shutil.which("latexmk"):
        code = subprocess.run(["latexmk", "-pdf", "-interaction=nonstopmode", "-halt-on-error", "-outdir=build", "main.tex"], cwd=ROOT / "paper",
                              stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode
        if code:
            print("LaTeX failed, see paper/build/main.log")
            return code
        shutil.copy(ROOT / "paper/build/main.pdf", ROOT / "paper/shadows-of-time.pdf")
        print(">> paper/shadows-of-time.pdf")
    else:
        print(">> latexmk not found, PDF not rebuilt")
    after = {p.name: json.loads(p.read_text()) for p in (ROOT / "results").glob("*.json")}
    diff = differences(before, after)
    print("Same results as before." if not diff else f"{len(diff)} numbers changed:\n  " + "\n  ".join(diff[:30]))
    return 1 if diff else 0


if __name__ == "__main__":
    sys.exit(main())
