"""Add your own recordings to the dataset in recordings/.

Each recording is copied into recordings/<species>/ and gets a row in
recordings/<species>/metadata.csv with who recorded it, where, and under which license.
The default license is CC BY 4.0, so others can reuse the recordings with
credit. Files recorded with the soundboard's recorder come with a cues file
that lists when each clip was played, so responses can be scored later.
"""
from __future__ import annotations

import csv
import datetime as dt
import json
import shutil
from pathlib import Path

LICENSES = {
    "cc0": "https://creativecommons.org/publicdomain/zero/1.0/",
    "cc-by": "https://creativecommons.org/licenses/by/4.0/",
    "cc-by-sa": "https://creativecommons.org/licenses/by-sa/4.0/",
    "cc-by-nc": "https://creativecommons.org/licenses/by-nc/4.0/",
    "cc-by-nc-sa": "https://creativecommons.org/licenses/by-nc-sa/4.0/",
}
FIELDS = ["file", "recordist", "license", "date", "location", "kind", "cues", "notes"]


def _cues(path: str | Path | None) -> str:
    """Turn a cues .json into 'seconds:type;...' for the CSV."""
    if not path:
        return ""
    data = json.loads(Path(path).read_text())
    return ";".join(f"{c['t']:.2f}:{c['type']}" for c in data.get("cues", []))


def parse_cues(s: str) -> list[tuple[float, str]]:
    """'3.50:common-2;40.00:waxbill-0' -> [(3.5, 'common-2'), (40.0, 'waxbill-0')]"""
    out = []
    for part in filter(None, (s or "").split(";")):
        t, typ = part.split(":", 1)
        out.append((float(t), typ))
    return out


def add_recording(file: str | Path, recordist: str, location: str,
                  license: str = "cc-by", date: str | None = None,
                  kind: str = "spontaneous", cues: str | Path | None = None,
                  notes: str = "", dir: str | Path = "recordings/common") -> Path:
    src = Path(file)
    if not src.exists():
        raise SystemExit(f"No such file: {src}")
    lic = LICENSES.get(license.lower(), license)
    if "creativecommons.org" not in lic:
        raise SystemExit(f"Use a Creative Commons license, one of: {', '.join(LICENSES)}")
    if "-nd" in lic:
        raise SystemExit("No-derivatives licenses can't be clipped for the soundboard")

    d = Path(dir)
    d.mkdir(parents=True, exist_ok=True)
    date = date or dt.date.today().isoformat()
    name = src.name if src.name.startswith(date) else f"{date}_{src.name}"
    dest = d / name
    if dest.exists():
        raise SystemExit(f"{dest} already exists")
    shutil.copy(src, dest)

    meta = d / "metadata.csv"
    new = not meta.exists()
    with open(meta, "a", newline="") as fh:
        w = csv.DictWriter(fh, FIELDS)
        if new:
            w.writeheader()
        w.writerow({"file": name, "recordist": recordist, "license": lic,
                    "date": date, "location": location, "kind": kind,
                    "cues": _cues(cues), "notes": notes})
    return dest
