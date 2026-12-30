"""Step 2. data/complaints.csv -> data/embeddings.npy (one vector per complaint, same order).

    uv run python scripts/s2_embed.py        (about 15 minutes on a laptop processor)
"""

import time

import numpy as np
import pandas as pd

from complaintlens.clean import clean
from complaintlens.config import COMPLAINTS, EMBEDDINGS, LENGTH_AVERAGES, RAW_EMBEDDINGS, SEED
from complaintlens.embed import raw_embed, remove_length

LENGTHS = np.array([8, 15, 30, 60, 120, 240])  # in words

if __name__ == "__main__":
    start = time.time()
    df = pd.read_csv(COMPLAINTS, dtype=str)
    texts = df["text"].map(clean)
    n_words = texts.str.split().str.len()
    if not RAW_EMBEDDINGS.exists():  # the slow part; delete the file to do it again
        np.save(RAW_EMBEDDINGS, raw_embed(texts.tolist(), progress=True))
    raw = np.load(RAW_EMBEDDINGS)

    # The average vector of texts of each length: the same 600 long TRAINING complaints, cut shorter
    # and shorter. Same subjects every time, so what changes between the averages is the length.
    sample = texts[(df["split"] == "train") & (n_words >= 240)].sample(600, random_state=SEED)
    averages = [raw_embed([" ".join(t.split()[:n]) for t in sample]).mean(0) for n in LENGTHS]
    np.savez(LENGTH_AVERAGES, lengths=LENGTHS, vectors=np.stack(averages))

    vectors = remove_length(raw, n_words.to_numpy())
    np.save(EMBEDDINGS, vectors)
    print(vectors.shape, f"in {time.time() - start:.0f} s")
