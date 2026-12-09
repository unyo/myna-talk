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
