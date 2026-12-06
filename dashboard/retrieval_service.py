"""Runtime retrieval over the synthetic public gallery only."""
from dataclasses import dataclass

import numpy as np
from PIL import Image

from public_runtime import IntegrityError, decode, require


@dataclass(frozen=True)
class Match:
    rank: int
    image: Image.Image
    similarity: float


def get_query_image(runtime, case):
    if case not in runtime.queries:
        raise IntegrityError("Choose an available demo query.")
    return decode(runtime.images[case])


def rank(runtime, case, encode):
    query = encode(get_query_image(runtime, case))
    require(query.shape == (384,) and np.isclose(np.linalg.norm(query), 1))
    scores = np.asarray([float(np.dot(query, target)) for target in runtime.vectors])
    require(np.isfinite(scores).all())
    return [(runtime.gallery[i], float(scores[i])) for i in np.argsort(-scores, kind="stable")[:5]]


def top5(runtime, case, encode):
    return [Match(i, decode(runtime.images[name]), score)
            for i, (name, score) in enumerate(rank(runtime, case, encode), 1)]
