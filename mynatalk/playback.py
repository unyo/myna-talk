"""Playback experiment design and response scoring.

Scientific playback needs controls, otherwise "the bird answered" is just
anecdote. Each trial plays one stimulus, with a silent control and a
different-species control interleaved in random order. Response is scored
as the change in call rate in the window after the stimulus versus before.
"""
from __future__ import annotations

import csv
import random
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import soundfile as sf

from .segment import SR, segment

CONDITIONS = ("call_type", "silence", "control_species")


@dataclass
class Trial:
    index: int
    condition: str
    stimulus: str  # file path, or "" for silence


def plan_trials(call_type_files: list[str], control_files: list[str],
                n_per_condition: int = 10, seed: int = 0) -> list[Trial]:
    rng = random.Random(seed)
    trials = []
    for cond in CONDITIONS:
        for _ in range(n_per_condition):
            if cond == "call_type":
                stim = rng.choice(call_type_files)
            elif cond == "control_species":
                stim = rng.choice(control_files)
            else:
                stim = ""
            trials.append(Trial(0, cond, stim))
    rng.shuffle(trials)
    for i, t in enumerate(trials):
        t.index = i
    return trials


def write_plan(trials: list[Trial], path: str | Path) -> None:
    with open(path, "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["trial", "condition", "stimulus"])
        for t in trials:
            w.writerow([t.index, t.condition, t.stimulus])


def build_stimulus(calls: list[np.ndarray], gap: float = 0.4, sr: int = SR,
                   level: float = 0.5) -> np.ndarray:
    """Concatenate calls with short gaps, peak-normalised so volume is fixed."""
    silence = np.zeros(int(gap * sr))
    y = np.concatenate([x for c in calls for x in (c, silence)])
    return level * y / (np.max(np.abs(y)) + 1e-9)


def save_stimulus(y: np.ndarray, path: str | Path, sr: int = SR) -> None:
    sf.write(str(path), y, sr)


def response_score(recording: np.ndarray, stim_time: float, window: float = 30.0,
                   sr: int = SR) -> float:
    """Calls per second in the window after the stimulus minus the window before."""
    n = len(recording)
    a = max(0, int((stim_time - window) * sr))
    b = int(stim_time * sr)
    c = min(n, int((stim_time + window) * sr))
    before = segment(recording[a:b], sr=sr)
    after = segment(recording[b:c], sr=sr)
    return len(after) / max(1e-9, (c - b) / sr) - len(before) / max(1e-9, (b - a) / sr)
