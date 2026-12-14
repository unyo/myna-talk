import numpy as np

from mynatalk.cluster import cluster_calls
from mynatalk.embed import embed
from mynatalk.playback import plan_trials, response_score
from mynatalk.segment import SR, segment


def chirp(f0, f1, dur, sr=SR):
    t = np.linspace(0, dur, int(dur * sr), endpoint=False)
    f = np.linspace(f0, f1, t.size)
    y = np.sin(2 * np.pi * np.cumsum(f) / sr)
    return y * np.hanning(t.size)


def make_recording(kinds, rng, sr=SR):
    """Noise bed with chirps of two distinct types placed every ~1 s."""
    parts, truth = [], []
    for k in kinds:
        parts.append(0.01 * rng.standard_normal(int(0.6 * sr)))
        y = chirp(1500, 3000, 0.25) if k == 0 else chirp(5000, 3500, 0.4)
        parts.append(0.5 * y * rng.uniform(0.7, 1.0))
        truth.append(k)
    parts.append(0.01 * rng.standard_normal(int(0.6 * sr)))
    return np.concatenate(parts), truth


def test_segment_finds_calls():
    rng = np.random.default_rng(0)
    y, truth = make_recording([0, 1] * 5, rng)
    calls = segment(y)
    assert len(calls) == len(truth)


def test_cluster_recovers_two_types():
    rng = np.random.default_rng(1)
    kinds = list(rng.integers(0, 2, 60))
    y, truth = make_recording(kinds, rng)
    calls = segment(y)
    assert len(calls) == 60
    labels = cluster_calls(embed(calls), min_cluster_size=8)
    found = set(labels) - {-1}
    assert len(found) == 2
    # each cluster should be pure with respect to the true type
    for lab in found:
        assert len({truth[i] for i in np.flatnonzero(labels == lab)}) == 1


def test_trial_plan_balanced():
    trials = plan_trials(["a.wav"], ["b.wav"], n_per_condition=5)
    assert len(trials) == 15
    assert sum(t.condition == "silence" for t in trials) == 5


def test_response_score_detects_increase():
    rng = np.random.default_rng(2)
    quiet = 0.01 * rng.standard_normal(10 * SR)
    busy, _ = make_recording([0] * 8, rng)
    rec = np.concatenate([quiet, busy])
    assert response_score(rec, stim_time=10.0, window=10.0) > 0


def test_license_filter():
    from mynatalk.site import license_ok
    assert license_ok("//creativecommons.org/licenses/by-nc-sa/4.0/")
    assert license_ok("//creativecommons.org/licenses/by/4.0/")
    assert not license_ok("//creativecommons.org/licenses/by-nc-nd/4.0/")
    assert not license_ok("")


def test_add_recording(tmp_path):
    import csv, json
    import soundfile as sf
    from mynatalk.contrib import add_recording, parse_cues
    from mynatalk.site import _licenses
    src = tmp_path / "rec.wav"
    sf.write(str(src), np.zeros(SR), SR)
    cues = tmp_path / "rec.cues.json"
    cues.write_text(json.dumps({"cues": [{"t": 3.5, "type": "common-2"}, {"t": 40, "type": "waxbill-0"}]}))
    d = tmp_path / "recordings"
    dest = add_recording(src, "Me", "Kaneohe, Hawaii", date="2026-12-09",
                         kind="response", cues=cues, dir=d)
    assert dest.name == "2026-12-09_rec.wav" and dest.exists()
    row = next(csv.DictReader(open(d / "metadata.csv")))
    assert row["license"] == "https://creativecommons.org/licenses/by/4.0/"
    assert parse_cues(row["cues"]) == [(3.5, "common-2"), (40.0, "waxbill-0")]
    lic = _licenses([tmp_path / "missing.csv", d / "metadata.csv"])
    assert lic["2026-12-09_rec.wav"]["recordist"] == "Me"


def test_band_changes_what_is_found():
    """A high waxbill-style chirp is found in the waxbill band, not below it."""
    from mynatalk import band
    rng = np.random.default_rng(3)
    parts = []
    for _ in range(6):
        parts.append(0.01 * rng.standard_normal(int(0.6 * SR)))
        parts.append(0.5 * chirp(8800, 9800, 0.15))
    parts.append(0.01 * rng.standard_normal(int(0.6 * SR)))
    y = np.concatenate(parts)
    assert len(segment(y, band=band("waxbill"))) == 6
    assert len(segment(y, band=band("common"))) < 6
