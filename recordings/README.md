# Our own recordings

Recordings in this folder are added to the analysis next to the Xeno-canto
recordings, and they show up on the soundboard with credit.

## Adding a recording

From a checkout of the repo:

```
mynatalk add path/to/clip.webm --recordist "Your Name" --location "Kaneohe, Oahu, Hawaii"
git add recordings && git commit -m "Add recording" && git push
```

On GitHub's website: use **Add file > Upload files** in this folder, then
edit `metadata.csv` and add a row for the file.

The default license is CC BY 4.0, which lets anyone reuse the recording if
they credit you. Pass `--license cc0` to give it to the public domain, or
`--license cc-by-nc-sa` to match most Xeno-canto recordings.

## Response recordings

The soundboard's **Record** button records from your mic while you play
clips. When you stop it, it saves the audio plus a `cues.json` that says when
each clip was played. Add both:

```
mynatalk add myna-2026-12-09T10-00.webm --cues myna-2026-12-09T10-00.cues.json \
  --kind response --recordist "Your Name" --location "Kaneohe, Oahu, Hawaii"
```

Keep playback short and infrequent, and record only where you're allowed to.

## Metadata columns

- `file`, `recordist`, `license`, `date`, `location`
- `kind`: `spontaneous` (just birds calling) or `response` (recorded around playback)
- `cues`: `seconds:type` pairs separated by `;`, the times a clip of each call type was played
- `notes`: anything else, such as the number of birds or the weather
