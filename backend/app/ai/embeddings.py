"""Offline lexical embeddings (feature hashing of words and character trigrams).

This is deliberately simple and needs no model download. It matches shared wording, not meaning;
swap `embed` for a semantic model (same dimension, then re-ingest) to improve recall.
"""
import hashlib
import math
import re

from ..models import EMBEDDING_DIM

STOPWORDS = set("""a an the is are was were be been do does did can could should would will what which who how why
when where of in on at to for from with about and or not i me my you your it its this that these those am have has
had mean means meaning tell explain please there their they them as by if more some any""".split())


def tokens(text: str) -> list[str]:
    words = re.findall(r"[a-z0-9]+", text.lower().replace("haem", "hem"))  # British and US spellings match
    return [w[:-1] if len(w) > 3 and w.endswith("s") and not w.endswith("ss") else w
            for w in words if w not in STOPWORDS and len(w) > 1]


def embed(text: str) -> list[float]:
    vec = [0.0] * EMBEDDING_DIM
    for word in tokens(text):
        padded = f"#{word}#"
        for feature, weight in [(word, 1.0)] + [(padded[i:i + 3], 0.3) for i in range(len(padded) - 2)]:
            h = int.from_bytes(hashlib.blake2b(feature.encode(), digest_size=8).digest(), "big")
            vec[h % EMBEDDING_DIM] += weight if h >> 63 else -weight
    norm = math.sqrt(sum(v * v for v in vec)) or 1.0
    return [v / norm for v in vec]
