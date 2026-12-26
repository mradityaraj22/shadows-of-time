"""Download only the parts of JPL's ephemerides this project needs (Sun, Moon and Earth).

DE441 (2000 BCE to 2101 CE) runs the engine. DE422 (2000 BCE to 520 CE) is used only to cross-check ancient dates.
The full files are 3.3 GB and 0.65 GB. JPL's server allows byte ranges, so jplephem can copy just the needed
pieces (about 300 MB and 180 MB). Certificates are checked against the operating system's own store.
Run: uv run python scripts/fetch_ephemeris.py
"""
import hashlib
import pathlib
import sys

import truststore

truststore.inject_into_ssl()

ROOT = pathlib.Path(__file__).resolve().parents[1]
BASE = "https://ssd.jpl.nasa.gov/ftp/eph/planets/bsp/"
FILES = {"de441": (-2000, 2101), "de422": (-2000, 520)}


def body_hash(path):
    """Hash of the numbers only (the file comment names the jplephem version)."""
    from jplephem.daf import DAF
    h = hashlib.sha256()
    with open(path, "rb") as f:
        daf = DAF(f)
        for _, v in daf.summaries():
            h.update(daf.read_array(v[-2], v[-1]).tobytes())
    return h.hexdigest()


def fetch(name, start, end):
    out = ROOT / "cache" / f"{name}_excerpt.bsp"
    sha = ROOT / "data" / f"{name}_excerpt.sha256"
    out.parent.mkdir(exist_ok=True)
    if not out.exists():
        from jplephem.calendar import compute_julian_date
        from jplephem.daf import DAF
        from jplephem.excerpter import RemoteFile, write_excerpt
        from jplephem.spk import SPK
        tmp = out.with_suffix(".part")
        with RemoteFile(BASE + name + ".bsp") as remote:
            spk = SPK(DAF(remote))
            want = [s for s, seg in zip(spk.daf.summaries(), spk.segments) if seg.target in (3, 10, 301, 399)]
            with open(tmp, "w+b") as f:
                write_excerpt(spk, f, compute_julian_date(start), compute_julian_date(end), want)
        tmp.rename(out)
    got = body_hash(out)
    if sha.exists():
        if sha.read_text().split()[0] != got:
            sys.exit(f"{name}: checksum mismatch: {got}")
        print(f"{name} ok, {out.stat().st_size / 1e6:.0f} MB")
    else:
        sha.write_text(f"{got}  {name}_excerpt.bsp (coefficient data)\n")
        print(f"{name}: wrote checksum {got}")


if __name__ == "__main__":
    for name, (start, end) in FILES.items():
        fetch(name, start, end)
