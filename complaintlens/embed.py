"""Step 2: turn a text into 384 numbers (its embedding) with a pretrained multilingual encoder.

Two texts with a similar meaning get vectors that point in a similar direction, even when the
words or the language differ. The encoder is *frozen*: we use it as it is, without training it.

One correction: the raw vectors also say how LONG a text is, so a short question finds short
complaints instead of complaints about the same subject. We measured the average vector of texts
of 8, 15, 30... words, and we subtract the one of the right length ("remove_length").
"""

from functools import lru_cache

import numpy as np
import torch
from transformers import AutoModel, AutoTokenizer

from complaintlens.config import ENCODER, LENGTH_AVERAGES, MAX_TOKENS


@lru_cache(maxsize=1)
def _load():
    return AutoTokenizer.from_pretrained(ENCODER), AutoModel.from_pretrained(ENCODER).eval()


@lru_cache(maxsize=1)
def _averages() -> tuple[np.ndarray, np.ndarray]:
    file = np.load(LENGTH_AVERAGES)  # made by scripts/s2_embed.py
    return file["lengths"], file["vectors"]


def remove_length(vectors: np.ndarray, n_words: np.ndarray) -> np.ndarray:
    """Subtract the average vector of texts of about the same length, then go back to length 1."""
    lengths, averages = _averages()
    distance = np.abs(np.log(np.maximum(n_words, 1))[:, None] - np.log(lengths))  # 15 to 30 = 30 to 60
    out = vectors - averages[distance.argmin(1)]
    return out / np.linalg.norm(out, axis=1, keepdims=True)


def embed(texts: list[str]) -> np.ndarray:
    """One vector of length 1 per text, so that a dot product is a cosine similarity."""
    return remove_length(raw_embed(texts), np.array([len(t.split()) for t in texts]))


@torch.inference_mode()
def raw_embed(texts: list[str], batch_size: int = 32, progress: bool = False) -> np.ndarray:
    """What the encoder gives, before the length correction."""
    tokenizer, model = _load()
    order = sorted(range(len(texts)), key=lambda i: len(texts[i]))  # similar lengths together
    out = np.zeros((len(texts), model.config.hidden_size), dtype=np.float32)
    for start in range(0, len(texts), batch_size):
        rows = order[start : start + batch_size]
        batch = tokenizer(
            ["query: " + texts[i] for i in rows],  # the prefix E5 was trained with
            padding=True, truncation=True, max_length=MAX_TOKENS, return_tensors="pt",
        )
        tokens = model(**batch).last_hidden_state  # one vector per token
        mask = batch["attention_mask"].unsqueeze(-1)  # 0 for padding
        mean = (tokens * mask).sum(1) / mask.sum(1)  # mean pooling: one vector per text
        out[rows] = torch.nn.functional.normalize(mean, dim=1).numpy()
        if progress and start // batch_size % 50 == 0:
            print(f"{start + len(rows):>6} / {len(texts)}", flush=True)
    return out
