import numpy as np
from sklearn.decomposition import NMF

from core.errors import DomainError

ORIENTATIONS = ("original", "reversed")
SIDES = ("left", "right")


def fit(reference):
    samples = np.asarray(reference, dtype=float)
    if len(samples) < 10 or np.linalg.matrix_rank(samples) < 2:
        raise DomainError(409, "A construction needs at least ten diverse reference traces")
    model = NMF(n_components=2, random_state=23, init="nndsvda", max_iter=3000, tol=1e-5)
    model.fit(samples)
    return model


def project(model, signals):
    signals = np.asarray(signals, dtype=float)
    weights = model.transform(signals)
    reconstructed = model.inverse_transform(weights)
    rmses = np.sqrt(np.mean(np.square(signals - reconstructed), axis=1))
    return weights.round(6), reconstructed.round(6), rmses


def reconstruct(reference, left, right):
    """Fit the pinned reference cohort once, then project both coupons in both reading orders.

    The left and right coupons were copied off the same fixture, so their start points flip
    together; the only candidate orders are (left, right) as received and both traces read
    back-to-front. A single-side flip is never considered.
    """
    model = fit(reference)
    received = [list(left), list(right)]
    signals = [received[0], received[1], received[0][::-1], received[1][::-1]]
    weights, reconstructed, rmses = project(model, signals)

    orientations = {}
    orientation_rmse = {}
    for order_index, orientation in enumerate(ORIENTATIONS):
        sides = {}
        side_rmse = {}
        for side_index, side in enumerate(SIDES):
            index = order_index * len(SIDES) + side_index
            sides[side] = {
                "weights": weights[index].tolist(),
                "reconstructed": reconstructed[index].tolist(),
                "rmse": float(rmses[index]),
            }
            side_rmse[side] = float(rmses[index])
        orientations[orientation] = sides
        orientation_rmse[orientation] = side_rmse

    return {
        "profiles": model.components_.round(6).tolist(),
        "reference_size": len(reference),
        "orientations": orientations,
        "orientation_rmse": orientation_rmse,
    }
