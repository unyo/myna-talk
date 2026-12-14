# myna-talk

Find the call types in recordings of Hawaii's introduced birds: the common myna (*Acridotheres tristis*) and the common waxbill (*Estrilda astrild*). Jungle, crested and hill mynas are supported too., publish them as a listenable web page, and plan careful playback experiments.

## Pipeline

1. `mynatalk fetch --species common --loc Hawaii` downloads Xeno-canto recordings made in Hawaii (as of Dec 2026: 11 myna and 8 waxbill recordings, with `--species waxbill`). It needs a free API key in `XC_API_KEY`. Leave out `--loc` to get all locations.
2. `mynatalk add FILE --species waxbill --recordist NAME --location PLACE` adds your own recording to `recordings/<species>/`, CC BY 4.0 by default. See [recordings/README.md](recordings/README.md).
3. `mynatalk analyze data/common recordings/common --species common --out results/common --min-cluster-size 5` splits recordings into calls, embeds them, and clusters them into candidate call types. Short example clips per type go in `results/exemplars/`.
4. `mynatalk site --species common waxbill` builds `docs/` as a static soundboard: a section per species, one card per call type with clickable, keyboard-mapped pads, and credit for each recording. Its Record button records your mic while you play clips, then saves the audio and a cues file of when each clip played, ready for `mynatalk add`. To name types after listening, add a `labels.json` such as `{"common": {"0": "alarm rasp"}, "waxbill": {"1": "pit"}}`. Cluster numbers can change when the input recordings change.
5. `mynatalk plan --stimuli S --controls C` writes a randomized trial plan with silence and other-species controls.

## Publishing to GitHub Pages

1. Push this repo to GitHub.
2. Add a repository secret named `XC_API_KEY`.
3. In Settings > Pages, set the source to GitHub Actions.
4. Run the "Build and deploy site" workflow. It fetches, analyzes, builds and deploys. It also runs on every push to `main`.

You don't need a backend. All the audio processing runs in GitHub Actions, and the published site is only HTML, JavaScript and short WAV clips. Downloaded recordings are cached between runs. To fetch them again, change the cache key in `.github/workflows/pages.yml`.

Xeno-canto recordings carry per-recording Creative Commons licenses. The site lists the recordist and license for every clip. `site` drops clips whose recording is under a no-derivatives (ND) license or has no license, because an excerpt is an adaptation. NC licenses are kept, so keep the site non-commercial.

## What this is and isn't

Whale and other animal "conversation" work (Project CETI, Earth Species Project) took large labeled datasets and years of fieldwork. This project covers the first stage: discovering call types from public recordings. Calling a response a conversation needs controlled playback and statistics, which `plan` and `response_score` start to support.

Playback to wild birds should follow local rules and be kept short and infrequent. Common myna is invasive in Hawaii, but check permits for any field work.

## Adding a species

Add it to `SPECIES` and `NAMES` in `mynatalk/__init__.py`, with a `BANDS` entry if its calls sit outside 0.5–8 kHz and a `MIN_DURS` entry if its calls are shorter than 80 ms. Then add it to `SPECIES` in `.github/workflows/pages.yml`. Waxbills use 2–10 kHz and 30 ms.

## Better embeddings

The default `mel` embedder works offline. For stronger results, add a BirdNET or Perch embedder to `EMBEDDERS` in `mynatalk/embed.py`.

## Tests

```
pip install -e .[dev]
pytest
```
