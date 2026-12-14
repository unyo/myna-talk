"""Turn calls into fixed-length vectors.

`mel` works offline with no model downloads and is the default. For better
results swap in a pretrained bioacoustic embedder (BirdNET, Perch) by adding a
function to EMBEDDERS that maps a list of Calls (and a `band` keyword) to an (n, d) array.
"""
from __future__ import annotations

import librosa
import numpy as np

from .segment import BAND, SR, Call


def _mel_features(y: np.ndarray, sr: int = SR, n_mels: int = 48,
                  band: tuple[int, int] = BAND) -> np.ndarray:
    S = librosa.feature.melspectrogram(
        y=y, sr=sr, n_fft=1024, hop_length=256, n_mels=n_mels,
        fmin=band[0], fmax=band[1])
    L = librosa.power_to_db(S, ref=np.max)
    # resample time axis to a fixed 16 frames so calls of any length compare
    idx = np.linspace(0, L.shape[1] - 1, 16)
    grid = np.stack([np.interp(idx, np.arange(L.shape[1]), row) for row in L])
    dur = np.log(len(y) / sr)
    centroid = librosa.feature.spectral_centroid(y=y, sr=sr, n_fft=1024, hop_length=256).mean() / 1000
    return np.r_[grid.ravel(), dur, centroid]


def mel(calls: list[Call], band: tuple[int, int] = BAND) -> np.ndarray:
    return np.stack([_mel_features(c.audio, band=band) for c in calls])


EMBEDDERS = {"mel": mel}


def embed(calls: list[Call], method: str = "mel",
          band: tuple[int, int] = BAND) -> np.ndarray:
    if not calls:
        return np.empty((0, 0))
    return EMBEDDERS[method](calls, band=band)
