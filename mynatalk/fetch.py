"""Download myna recordings from Xeno-canto (API v3).

Needs a free API key: https://xeno-canto.org/account (set XC_API_KEY).
Each recording is licensed by its uploader; a licenses.csv is written next to
the audio so attribution is never lost.
"""
from __future__ import annotations

import csv
import os
import time
from pathlib import Path

import requests

from . import SPECIES

API = "https://xeno-canto.org/api/3/recordings"


def search(species: str, key: str, max_pages: int = 20,
           loc: str | None = None) -> list[dict]:
    genus, sp = SPECIES[species]
    query = f"gen:{genus} sp:{sp}"
    if loc:
        query += f' loc:"{loc}"'
    recs: list[dict] = []
    for page in range(1, max_pages + 1):
        r = requests.get(
            API,
            params={"query": query, "key": key, "page": page},
            timeout=30,
        )
        r.raise_for_status()
        data = r.json()
        recs.extend(data.get("recordings", []))
        if page >= int(data.get("numPages", 1)):
            break
        time.sleep(1)  # be polite
    return recs


def download(species: str, out_dir: str | Path, key: str | None = None,
             limit: int | None = None, loc: str | None = None) -> Path:
    key = key or os.environ.get("XC_API_KEY")
    if not key:
        raise SystemExit("Set XC_API_KEY (free key from xeno-canto.org/account)")
    out = Path(out_dir) / species
    out.mkdir(parents=True, exist_ok=True)
    recs = search(species, key, loc=loc)
    if limit:
        recs = recs[:limit]

    with open(out / "licenses.csv", "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["id", "recordist", "license", "country", "type", "url"])
        for rec in recs:
            dest = out / f"XC{rec['id']}.mp3"
            w.writerow([rec["id"], rec.get("rec"), rec.get("lic"),
                        rec.get("cnt"), rec.get("type"), rec.get("url")])
            if dest.exists():
                continue
            file_url = rec.get("file")
            if not file_url:
                continue
            with requests.get(file_url, stream=True, timeout=60) as r:
                r.raise_for_status()
                with open(dest, "wb") as fh2:
                    for chunk in r.iter_content(1 << 16):
                        fh2.write(chunk)
            time.sleep(0.5)
    return out
