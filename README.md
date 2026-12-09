# myna-talk

Find the call types in myna bird recordings (common myna, jungle myna, crested myna, hill myna), publish them as a listenable web page, and plan careful playback experiments.

## Pipeline

1. `mynatalk fetch --species common` downloads Xeno-canto recordings. It needs a free API key in `XC_API_KEY`.
2. `mynatalk analyze data/common` splits recordings into calls, embeds them, and clusters them into candidate call types. Short example clips per type go in `results/exemplars/`.
3. `mynatalk site` builds `docs/` as a static soundboard: one card per call type with clickable, keyboard-mapped pads, and credit for each recording. To name types after listening, add a `labels.json` such as `{"0": "alarm rasp"}`. Cluster numbers can change when the input recordings change.
4. `mynatalk plan --stimuli S --controls C` writes a randomized trial plan with silence and other-species controls.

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

## Better embeddings

The default `mel` embedder works offline. For stronger results, add a BirdNET or Perch embedder to `EMBEDDERS` in `mynatalk/embed.py`.

## Tests

```
pip install -e .[dev]
pytest
```
