"""Command line entry point: fetch, add, analyze, plan, site."""
from __future__ import annotations

import argparse
import csv
import json
from collections import Counter
from pathlib import Path

import soundfile as sf

from . import SPECIES, band, min_dur
from .cluster import cluster_calls, exemplars
from .embed import embed
from .fetch import download
from .playback import plan_trials, write_plan
from .segment import SR, segment_file

AUDIO = (".mp3", ".wav", ".flac", ".ogg", ".webm", ".m4a", ".opus")


def cmd_fetch(a):
    print(download(a.species, a.out, limit=a.limit, loc=a.loc))


def cmd_analyze(a):
    files = sorted(p for d in a.audio for p in Path(d).rglob("*")
                   if p.suffix.lower() in AUDIO)
    b = band(a.species)
    calls = []
    for f in files:
        calls.extend(segment_file(f, band=b, min_dur=min_dur(a.species)))
    print(f"{len(files)} files -> {len(calls)} calls")
    if len(calls) < a.min_cluster_size * 2:
        raise SystemExit("Not enough calls to cluster; fetch more audio")

    X = embed(calls, a.embedder, band=b)
    labels = cluster_calls(X, a.min_cluster_size)
    out = Path(a.out)
    (out / "exemplars").mkdir(parents=True, exist_ok=True)

    with open(out / "calls.csv", "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["file", "start", "end", "cluster"])
        for c, lab in zip(calls, labels):
            w.writerow([c.file, f"{c.start:.3f}", f"{c.end:.3f}", int(lab)])

    manifest = []
    for lab, idxs in exemplars(X, labels).items():
        for rank, i in enumerate(idxs):
            name = f"type{lab:02d}_{rank}.wav"
            sf.write(str(out / "exemplars" / name), calls[i].audio, SR)
            manifest.append({"cluster": lab, "audio": name, "source": calls[i].file,
                             "start": round(calls[i].start, 3),
                             "duration": round(calls[i].duration, 3)})
    (out / "exemplars.json").write_text(json.dumps(manifest, indent=1))

    counts = Counter(int(x) for x in labels)
    print("call types (cluster: size):", dict(sorted(counts.items())))
    print(f"Listen to {out / 'exemplars'} and name each type before any playback.")


def cmd_add(a):
    from .contrib import add_recording
    print(add_recording(a.file, a.recordist, a.location, a.license, a.date,
                        a.kind, a.cues, a.notes, Path(a.dir) / a.species))


def cmd_plan(a):
    stim = sorted(str(p) for p in Path(a.stimuli).glob("*.wav"))
    ctrl = sorted(str(p) for p in Path(a.controls).glob("*.wav"))
    if not stim or not ctrl:
        raise SystemExit("Need .wav files in both --stimuli and --controls")
    write_plan(plan_trials(stim, ctrl, a.n), a.out)
    print(f"wrote {a.out}")


def cmd_site(a):
    from .site import build_site
    sections = [(sp, Path(a.results) / sp) for sp in a.species]
    print(build_site(sections, a.data, a.recordings, a.out, a.title, a.labels))


def main(argv=None):
    p = argparse.ArgumentParser(prog="mynatalk")
    sub = p.add_subparsers(required=True)

    f = sub.add_parser("fetch", help="download recordings from Xeno-canto")
    f.add_argument("--species", choices=SPECIES, default="common")
    f.add_argument("--out", default="data")
    f.add_argument("--limit", type=int)
    f.add_argument("--loc", help='only recordings whose location matches, e.g. "Hawaii"')
    f.set_defaults(fn=cmd_fetch)

    an = sub.add_parser("analyze", help="segment, embed, cluster")
    an.add_argument("audio", nargs="+", help="one or more folders of audio")
    an.add_argument("--species", choices=SPECIES, default="common",
                    help="sets the frequency band and shortest call length")
    an.add_argument("--out", default="results/common")
    an.add_argument("--embedder", default="mel")
    an.add_argument("--min-cluster-size", type=int, default=8)
    an.set_defaults(fn=cmd_analyze)

    ad = sub.add_parser("add", help="add your own recording to recordings/")
    ad.add_argument("file")
    ad.add_argument("--species", choices=SPECIES, default="common")
    ad.add_argument("--recordist", required=True)
    ad.add_argument("--location", required=True, help='e.g. "Kaneohe, Oahu, Hawaii"')
    ad.add_argument("--license", default="cc-by",
                    help="cc0, cc-by, cc-by-sa, cc-by-nc, cc-by-nc-sa, or a license URL")
    ad.add_argument("--date", help="YYYY-MM-DD; defaults to today")
    ad.add_argument("--kind", choices=["spontaneous", "response"], default="spontaneous",
                    help="response = recorded right after playing a clip")
    ad.add_argument("--cues", help="cues .json saved by the soundboard's recorder")
    ad.add_argument("--notes", default="")
    ad.add_argument("--dir", default="recordings")
    ad.set_defaults(fn=cmd_add)

    pl = sub.add_parser("plan", help="randomized playback trial plan")
    pl.add_argument("--stimuli", required=True)
    pl.add_argument("--controls", required=True)
    pl.add_argument("--n", type=int, default=10)
    pl.add_argument("--out", default="trials.csv")
    pl.set_defaults(fn=cmd_plan)

    s = sub.add_parser("site", help="build a static page for GitHub Pages")
    s.add_argument("--species", nargs="+", choices=SPECIES, default=["common", "waxbill"],
                   help="one section per species, read from RESULTS/<species>")
    s.add_argument("--results", default="results")
    s.add_argument("--data", default="data", help="Xeno-canto downloads, DATA/<species>")
    s.add_argument("--recordings", default="recordings", help="our own, RECORDINGS/<species>")
    s.add_argument("--out", default="docs")
    s.add_argument("--title", default="Hawaii bird call types")
    s.add_argument("--labels", default="labels.json",
                   help='optional JSON naming types, e.g. {"common": {"0": "alarm"}}')
    s.set_defaults(fn=cmd_site)

    a = p.parse_args(argv)
    a.fn(a)


if __name__ == "__main__":
    main()
