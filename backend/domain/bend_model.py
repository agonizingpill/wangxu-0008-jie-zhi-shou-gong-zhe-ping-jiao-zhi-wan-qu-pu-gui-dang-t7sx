import numpy as np
from sklearn.decomposition import NMF

from core.errors import DomainError


def reconstruct(reference, signals):
    samples = np.asarray(reference, dtype=float)
    if len(samples) < 10 or np.linalg.matrix_rank(samples) < 2:
        raise DomainError(409, "A construction needs at least ten diverse reference traces")
    model = NMF(n_components=2, random_state=23, init="nndsvda", max_iter=3000, tol=1e-5)
    model.fit(samples)
    signals = np.asarray(signals, dtype=float)
    weights = model.transform(signals)
    reconstructed = model.inverse_transform(weights)
    rmses = np.sqrt(np.mean(np.square(signals - reconstructed), axis=1))
    return {
        "profiles": model.components_.round(6).tolist(),
        "weights": weights.round(6).tolist(),
        "reconstructed": reconstructed.round(6).tolist(),
        "rmse": rmses.tolist(),
        "reference_size": len(samples),
    }
