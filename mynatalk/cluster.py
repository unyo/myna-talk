"""Group call embeddings into candidate call types."""
from __future__ import annotations

import numpy as np
from sklearn.cluster import HDBSCAN
from sklearn.decomposition import PCA
from sklearn.preprocessing import StandardScaler


def cluster_calls(X: np.ndarray, min_cluster_size: int = 8,
                  n_components: int = 20) -> np.ndarray:
    """Return integer labels per call; -1 means unclustered noise."""
    Z = StandardScaler().fit_transform(X)
    k = min(n_components, Z.shape[0] - 1, Z.shape[1])
    Z = PCA(n_components=k, random_state=0).fit_transform(Z)
    return HDBSCAN(min_cluster_size=min_cluster_size).fit_predict(Z)


def project_2d(X: np.ndarray) -> np.ndarray:
    """2-D layout for plotting. Uses UMAP if installed, else PCA."""
    Z = StandardScaler().fit_transform(X)
    try:
        import umap  # type: ignore
        return umap.UMAP(n_components=2, random_state=0).fit_transform(Z)
    except ImportError:
        return PCA(n_components=2, random_state=0).fit_transform(Z)


def exemplars(X: np.ndarray, labels: np.ndarray, per_cluster: int = 3) -> dict[int, list[int]]:
    """Indices of the calls closest to each cluster centroid, for listening."""
    out: dict[int, list[int]] = {}
    Z = StandardScaler().fit_transform(X)
    for lab in sorted(set(labels) - {-1}):
        idx = np.flatnonzero(labels == lab)
        d = np.linalg.norm(Z[idx] - Z[idx].mean(axis=0), axis=1)
        out[int(lab)] = idx[np.argsort(d)[:per_cluster]].tolist()
    return out
