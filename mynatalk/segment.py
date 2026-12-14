"""Split recordings into individual calls with a simple energy detector."""
from __future__ import annotations

import subprocess
from dataclasses import dataclass
from pathlib import Path

import librosa
import numpy as np

SR = 22050
# Default band; myna vocalizations sit roughly between 0.5 and 8 kHz.
BAND = (500, 8000)


@dataclass
class Call:
    file: str
    start: float
    end: float
    audio: np.ndarray

    @property
    def duration(self) -> float:
        return self.end - self.start


def load(path: str | Path, sr: int = SR) -> np.ndarray:
    try:
        y, _ = librosa.load(str(path), sr=sr, mono=True)
        return y
    except Exception:
        # Browser recordings (webm/opus, m4a) need ffmpeg to decode.
        out = subprocess.run(
            ["ffmpeg", "-v", "error", "-i", str(path), "-f", "f32le",
             "-ac", "1", "-ar", str(sr), "-"],
            capture_output=True, check=True).stdout
        return np.frombuffer(out, dtype=np.float32).copy()


def bandpass_energy(y: np.ndarray, sr: int = SR, hop: int = 256,
                    band: tuple[int, int] = BAND) -> np.ndarray:
    S = np.abs(librosa.stft(y, n_fft=1024, hop_length=hop)) ** 2
    freqs = librosa.fft_frequencies(sr=sr, n_fft=1024)
    mask = (freqs >= band[0]) & (freqs <= band[1])
    return S[mask].sum(axis=0)


def segment(y: np.ndarray, sr: int = SR, hop: int = 256, min_dur: float = 0.08,
            max_dur: float = 3.0, merge_gap: float = 0.05,
            thresh_db: float = 12.0, file: str = "",
            band: tuple[int, int] = BAND) -> list[Call]:
    """Return calls whose band energy exceeds the noise floor by thresh_db."""
    e = bandpass_energy(y, sr, hop, band)
    db = 10 * np.log10(e + 1e-12)
    floor = np.percentile(db, 20)
    active = db > floor + thresh_db

    # run-length encode the active frames
    edges = np.flatnonzero(np.diff(np.r_[0, active.astype(int), 0]))
    spans = list(zip(edges[::2], edges[1::2]))

    # merge spans separated by tiny gaps
    gap = int(merge_gap * sr / hop)
    merged: list[list[int]] = []
    for s, t in spans:
        if merged and s - merged[-1][1] <= gap:
            merged[-1][1] = t
        else:
            merged.append([s, t])

    calls = []
    for s, t in merged:
        start, end = s * hop / sr, t * hop / sr
        if not (min_dur <= end - start <= max_dur):
            continue
        pad = int(0.02 * sr)
        a, b = max(0, int(start * sr) - pad), min(len(y), int(end * sr) + pad)
        calls.append(Call(file, start, end, y[a:b]))
    return calls


def segment_file(path: str | Path, **kw) -> list[Call]:
    return segment(load(path), file=Path(path).name, **kw)
