"""Download only the part of JPL DE441 this project needs (Sun, Moon, Earth, 2000 BCE to 2101 CE).

The full file is 3.3 GB. JPL's server allows byte ranges, so jplephem can copy just the needed
pieces (about 230 MB). Certificates are checked against the operating system's own store.
Run: uv run python scripts/fetch_ephemeris.py
"""
import hashlib
import pathlib
import sys

import truststore

truststore.inject_into_ssl()

URL = "https://ssd.jpl.nasa.gov/ftp/eph/planets/bsp/de441.bsp"
OUT = pathlib.Path(__file__).resolve().parents[1] / "cache" / "de441_excerpt.bsp"
SHA = OUT.parents[1] / "data" / "de441_excerpt.sha256"
START, END = -2000, 2101


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def body_hash(path):
    """Hash of the numbers only (the file comment names the jplephem version)."""
    from jplephem.daf import DAF
    h = hashlib.sha256()
    with open(path, "rb") as f:
        daf = DAF(f)
        for _, v in daf.summaries():
            h.update(daf.read_array(v[-2], v[-1]).tobytes())
    return h.hexdigest()


def main():
    OUT.parent.mkdir(exist_ok=True)
    if not OUT.exists():
        from jplephem.calendar import compute_julian_date
        from jplephem.daf import DAF
        from jplephem.excerpter import RemoteFile, write_excerpt
        from jplephem.spk import SPK
        tmp = OUT.with_suffix(".part")
        with RemoteFile(URL) as remote:
            spk = SPK(DAF(remote))
            want = [s for s, seg in zip(spk.daf.summaries(), spk.segments) if seg.target in (3, 10, 301, 399)]
            with open(tmp, "w+b") as f:
                write_excerpt(spk, f, compute_julian_date(START), compute_julian_date(END), want)
        tmp.rename(OUT)
    got = body_hash(OUT)
    if SHA.exists():
        if SHA.read_text().split()[0] != got:
            sys.exit(f"ephemeris checksum mismatch: {got}")
        print("ephemeris ok", OUT.stat().st_size / 1e6, "MB")
    else:
        SHA.write_text(got + "  de441_excerpt.bsp (coefficient data)\n")
        print("wrote checksum", got)


if __name__ == "__main__":
    main()
