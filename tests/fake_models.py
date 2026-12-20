"""Tiny stand-in embedders (hashed bag of words) so tests run without downloading models."""

import re
import types
import zlib

import numpy as np


def _tokens(text):
    return re.findall(r"[a-z0-9]+", text.lower())


class FakeDense:
    def __init__(self, model_name=None):
        pass

    def embed(self, texts):
        for text in texts:
            vec = np.zeros(384)
            for tok in _tokens(text):
                vec[zlib.crc32(tok.encode()) % 384] += 1.0
            norm = np.linalg.norm(vec)
            yield vec / norm if norm else vec


class FakeSparse:
    def __init__(self, model_name=None):
        pass

    def embed(self, texts):
        for text in texts:
            counts = {}
            for tok in _tokens(text):
                idx = zlib.crc32(tok.encode()) % 100000
                counts[idx] = counts.get(idx, 0) + 1.0
            yield types.SimpleNamespace(
                indices=np.array(list(counts.keys()), dtype=np.int64),
                values=np.array(list(counts.values()), dtype=np.float64),
            )
