"""Build a static, GitHub Pages-ready soundboard of discovered call types.

Reads results/<species>/exemplars.json + exemplars/*.wav written by `analyze`,
copies the audio, and writes docs/index.html. No backend is needed: the page
is plain HTML and JavaScript that plays the copied clips.

Clips are short excerpts, which counts as adapting the recording, so clips
whose source recording is under a no-derivatives (ND) license, or whose
license is unknown, are left out.
"""
from __future__ import annotations

import csv
import html
import json
import shutil
from collections import defaultdict
from pathlib import Path

from . import NAMES

KEYS = "1234567890qwertyuiopasdfghjklzxcvbnm"


def _licenses(paths) -> dict[str, dict]:
    """Map audio file name to its credit row.

    Accepts Xeno-canto licenses.csv files (keyed by `id`) and the
    recordings/metadata.csv of our own recordings (keyed by `file`).
    """
    if isinstance(paths, (str, Path)):
        paths = [paths]
    out: dict[str, dict] = {}
    for path in map(Path, paths):
        if not path.exists():
            continue
        with open(path, newline="") as fh:
            for r in csv.DictReader(fh):
                name = r.get("file") or f"XC{r['id']}.mp3"
                r.setdefault("country", r.get("location", ""))
                out[name] = r
    return out


def license_ok(lic: str | None) -> bool:
    """True if a Creative Commons license allows publishing excerpts."""
    lic = (lic or "").lower()
    return "creativecommons.org" in lic and "-nd" not in lic


def _https(url: str) -> str:
    return "https:" + url if url.startswith("//") else url


def build_site(sections, data: str | Path = "data", recordings: str | Path = "recordings",
               out: str | Path = "docs", title: str = "Hawaii bird call types",
               labels: str | Path | None = None) -> Path:
    """Write the soundboard.

    sections: (species, results_dir) pairs, one board section each. Credits
    come from DATA/<species>/licenses.csv and RECORDINGS/<species>/metadata.csv.
    """
    out = Path(out)
    names: dict = {}
    if labels and Path(labels).exists():
        names = json.loads(Path(labels).read_text())

    audio_dir = out / "audio"
    if audio_dir.exists():
        shutil.rmtree(audio_dir)

    board = []
    k = 0
    for species, results in sections:
        results = Path(results)
        if not (results / "exemplars.json").exists():
            print(f"{species}: no results in {results}, skipped")
            continue
        manifest = json.loads((results / "exemplars.json").read_text())
        lic = _licenses([Path(data) / species / "licenses.csv",
                         Path(recordings) / species / "metadata.csv"])
        (audio_dir / species).mkdir(parents=True, exist_ok=True)

        by_type: dict[int, list[dict]] = defaultdict(list)
        skipped = 0
        for m in manifest:
            L = lic.get(m["source"], {})
            if not license_ok(L.get("license")):
                skipped += 1
                continue
            shutil.copy(results / "exemplars" / m["audio"], audio_dir / species / m["audio"])
            by_type[m["cluster"]].append({
                "audio": f"audio/{species}/{m['audio']}",
                "duration": m["duration"],
                "source": m["source"],
                "recordist": L.get("recordist") or "unknown",
                "license": _https(L.get("license") or ""),
                "url": _https(L.get("url") or ""),
                "country": L.get("country") or L.get("location") or "",
            })

        types = []
        for t in sorted(by_type):
            for c in by_type[t]:
                c["key"] = KEYS[k] if k < len(KEYS) else ""
                k += 1
            types.append({"type": t, "id": f"{species}-{t}",
                          "name": names.get(species, {}).get(str(t), ""),
                          "clips": by_type[t]})
        board.append({"species": species, "name": NAMES.get(species, species),
                      "types": types})
        print(f"{species}: {sum(len(t['clips']) for t in types)} clips in "
              f"{len(types)} types; {skipped} skipped for license")

    data_js = json.dumps(board).replace("</", "<\\/")
    page = PAGE.replace("__TITLE__", html.escape(title)).replace("__DATA__", data_js)
    out.mkdir(parents=True, exist_ok=True)
    (out / "index.html").write_text(page)
    (out / ".nojekyll").write_text("")
    return out / "index.html"


PAGE = """<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>__TITLE__</title>
<style>
:root{--bg:#faf8f3;--fg:#1d1d1b;--muted:#6b6a64;--card:#fff;--line:#e4e0d6;--acc:#c8691c}
@media (prefers-color-scheme:dark){:root{--bg:#161614;--fg:#eceae4;--muted:#9a978e;--card:#21211e;--line:#34332e;--acc:#f0954a}}
*{box-sizing:border-box}
body{font:16px/1.5 system-ui,sans-serif;background:var(--bg);color:var(--fg);max-width:64rem;margin:0 auto;padding:1.5rem 1rem 4rem}
h1{margin:.2rem 0}
a{color:var(--acc)}
p.lede{color:var(--muted);max-width:42rem}
.bar{display:flex;gap:1rem;align-items:center;flex-wrap:wrap;margin:1rem 0;color:var(--muted);font-size:.9rem}
.species{font-size:1.25rem;margin:1.8rem 0 .7rem}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(15rem,1fr));gap:1rem}
.card{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:.9rem}
.card h2{font-size:1rem;margin:0 0 .6rem;display:flex;justify-content:space-between;gap:.5rem}
.card h2 span{color:var(--muted);font-weight:400}
.pads{display:flex;flex-wrap:wrap;gap:.5rem}
button.pad{position:relative;flex:1 1 4rem;min-height:4rem;border:1px solid var(--line);border-radius:10px;background:var(--bg);color:var(--fg);font:inherit;cursor:pointer;overflow:hidden}
button.pad:hover{border-color:var(--acc)}
button.pad:focus-visible{outline:2px solid var(--acc);outline-offset:2px}
button.pad .k{position:absolute;top:.25rem;left:.4rem;font-size:.75rem;color:var(--muted);text-transform:uppercase}
button.pad .p{position:absolute;left:0;bottom:0;height:4px;width:0;background:var(--acc)}
button.pad.on{border-color:var(--acc)}
details{margin-top:.6rem;font-size:.8rem;color:var(--muted)}
details a{color:inherit}
details li{margin:.2rem 0}
footer{margin-top:2rem;font-size:.85rem;color:var(--muted)}
button.rec{font:inherit;border:1px solid var(--line);border-radius:999px;padding:.25rem .8rem;background:var(--card);color:var(--fg);cursor:pointer}
button.rec.live{background:#c62828;border-color:#c62828;color:#fff}
.saved{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:.7rem .9rem;margin-bottom:1rem;font-size:.9rem}
.saved a{margin-right:1rem}
</style></head><body>
<h1>__TITLE__</h1>
<p class="lede">These call types were found automatically by clustering recordings of birds in Hawaii: common mynas and common waxbills.
Each pad plays one of the clips closest to the center of its cluster. Click a pad or press its key.
A type has no name until someone has listened to it.</p>
<div class="bar"><label><input type="checkbox" id="overlap"> Let clips overlap</label>
<span>Esc stops all</span>
<button id="rec" class="rec">&#9679; Record</button><span id="recstat"></span></div>
<div id="saved" class="saved" hidden></div>
<div id="board"></div>
<footer>Recordings are from <a href="https://xeno-canto.org">xeno-canto.org</a>. Each clip's recordist and license are listed under its type.</footer>
<script>
const BOARD = __DATA__;
const boardEl = document.getElementById("board");
const overlap = document.getElementById("overlap");
const byKey = {};
const playing = new Set();
const esc = s => String(s).replace(/[&<>"]/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]));

function stopAll() {
  for (const a of playing) { a.pause(); a.currentTime = 0; a._btn.classList.remove("on"); a._bar.style.width = 0; }
  playing.clear();
}

// Recorder: records the mic while you play clips, then saves the audio and a
// cues file listing when each call type was played (seconds from start).
const recBtn = document.getElementById("rec"), recStat = document.getElementById("recstat");
const saved = document.getElementById("saved");
let rec = null, t0 = 0, cues = [], chunks = [], timer = null;

async function startRec() {
  let stream;
  try {
    stream = await navigator.mediaDevices.getUserMedia({audio: {
      echoCancellation: false, noiseSuppression: false, autoGainControl: false}});
  } catch (e) { recStat.textContent = "Microphone not available: " + e.message; return; }
  const type = ["audio/webm;codecs=opus", "audio/mp4", "audio/ogg"].find(t => MediaRecorder.isTypeSupported(t)) || "";
  rec = new MediaRecorder(stream, type ? {mimeType: type} : {});
  chunks = []; cues = [];
  rec.ondataavailable = e => chunks.push(e.data);
  rec.onstop = () => {
    stream.getTracks().forEach(t => t.stop());
    const mime = rec.mimeType || "audio/webm";
    const ext = mime.includes("mp4") ? "m4a" : mime.includes("ogg") ? "ogg" : "webm";
    const stamp = new Date(Date.now() - new Date().getTimezoneOffset() * 6e4).toISOString().slice(0, 19).replace(/:/g, "-");
    const base = "myna-" + stamp;
    const audioUrl = URL.createObjectURL(new Blob(chunks, {type: mime}));
    const cueUrl = URL.createObjectURL(new Blob([JSON.stringify({started: new Date(Date.now() - (performance.now() - t0)).toISOString(), cues}, null, 1)], {type: "application/json"}));
    saved.hidden = false;
    saved.innerHTML = `<strong>Recording ready.</strong> Save both files, then add them with <code>mynatalk add</code> (see recordings/README.md).<br>
      <audio controls src="${audioUrl}" style="width:100%;margin:.5rem 0"></audio>
      <a href="${audioUrl}" download="${base}.${ext}">Save audio</a><a href="${cueUrl}" download="${base}.cues.json">Save cues (${cues.length})</a>`;
    rec = null;
  };
  rec.start(1000);
  t0 = performance.now();
  recBtn.classList.add("live"); recBtn.innerHTML = "&#9632; Stop";
  timer = setInterval(() => {
    const s = Math.round((performance.now() - t0) / 1000);
    recStat.textContent = `Recording ${Math.floor(s / 60)}:${String(s % 60).padStart(2, "0")}, ${cues.length} clip${cues.length === 1 ? "" : "s"} played`;
  }, 500);
}

function stopRec() {
  clearInterval(timer); recStat.textContent = "";
  recBtn.classList.remove("live"); recBtn.innerHTML = "&#9679; Record";
  if (rec) rec.stop();
}

recBtn.onclick = () => rec ? stopRec() : startRec();
if (!window.MediaRecorder) recBtn.hidden = true;

function play(btn, a) {
  if (rec) cues.push({t: +((performance.now() - t0) / 1000).toFixed(2), type: a._type, clip: a._clip});
  if (!overlap.checked) stopAll();
  a.currentTime = 0;
  a.play();
  playing.add(a);
  btn.classList.add("on");
}

for (const sp of BOARD) {
  const h = document.createElement("h2");
  h.className = "species";
  h.textContent = sp.name;
  const grid = document.createElement("div");
  grid.className = "grid";
  boardEl.append(h, grid);
  for (const t of sp.types) {
    const card = document.createElement("div");
    card.className = "card";
    card.innerHTML = `<h2>${t.name ? esc(t.name) : "Type " + t.type}<span>${t.clips.length} clip${t.clips.length > 1 ? "s" : ""}</span></h2>`;
    const pads = document.createElement("div");
    pads.className = "pads";
    const credits = [];
    t.clips.forEach((c, i) => {
      const a = new Audio(c.audio);
      a.preload = "auto";
      const btn = document.createElement("button");
      btn.className = "pad";
      btn.title = `${c.duration.toFixed(2)} s from ${c.source}`;
      btn.innerHTML = `<span class="k">${esc(c.key)}</span>${i + 1}<span class="p"></span>`;
      a._btn = btn; a._bar = btn.querySelector(".p"); a._type = t.id; a._clip = c.audio;
      a.ontimeupdate = () => { a._bar.style.width = (100 * a.currentTime / (a.duration || 1)) + "%"; };
      a.onended = () => { playing.delete(a); btn.classList.remove("on"); a._bar.style.width = 0; };
      btn.onclick = () => play(btn, a);
      if (c.key) byKey[c.key] = [btn, a];
      pads.appendChild(btn);
      const link = c.url ? `<a href="${esc(c.url)}">${esc(c.source)}</a>` : esc(c.source);
      const lic = c.license ? `<a href="${esc(c.license)}">license</a>` : "";
      credits.push(`<li>${i + 1}: ${esc(c.recordist)}, ${link}${c.country ? ", " + esc(c.country) : ""}, ${lic}</li>`);
    });
    card.appendChild(pads);
    const d = document.createElement("details");
    d.innerHTML = `<summary>Credits</summary><ul>${credits.join("")}</ul>`;
    card.appendChild(d);
    grid.appendChild(card);
  }
}

if (!BOARD.length) boardEl.innerHTML = "<p>No clips to show yet.</p>";

document.addEventListener("keydown", e => {
  if (e.metaKey || e.ctrlKey || e.altKey || e.target.tagName === "INPUT" || e.target.tagName === "BUTTON" && e.key === " ") return;
  if (e.key === "Escape") return stopAll();
  const hit = byKey[e.key.toLowerCase()];
  if (hit) { e.preventDefault(); play(...hit); }
});
</script>
</body></html>
"""
