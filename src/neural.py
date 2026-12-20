"""Optional dual encoders. Run python -m src.neural to train the baseline."""
from functools import lru_cache
from pathlib import Path
import os
import random

import numpy as np

MODEL = Path(__file__).resolve().parents[1] / "models/tensorflow/encoder.keras"


def training_pairs(resumes, jobs, labels, limit=4000):
    """Sample one positive and one unlisted job per eligible training profile."""
    rng = random.Random(42)
    ids = sorted(jobs)
    candidates = sorted(r for r in resumes if int(r.split("_")[1]) >= 2000)
    rng.shuffle(candidates)
    pairs = []
    for rid in candidates:
        matches = labels.get(rid, set()).intersection(jobs)
        if not matches or len(matches) == len(ids):
            continue
        negative = rng.choice(ids)
        while negative in matches:
            negative = rng.choice(ids)
        pairs.extend([(rid, rng.choice(sorted(matches)), 1), (rid, negative, 0)])
        if len(pairs) >= limit * 2:
            break
    if not pairs:
        raise ValueError("Training requires raw matches and eligible profiles")
    return pairs


def fit(left, right, targets, path=MODEL, epochs=3):
    import tensorflow as tf
    from tensorflow import keras

    from src.tf_layers import FinalStateBiLSTM, FinalStateLSTM

    keras.utils.set_random_seed(42)
    tokens = keras.layers.TextVectorization(
        max_tokens=8000, output_sequence_length=48, standardize="lower"
    )
    tokens.adapt(tf.constant(left + right))
    text = keras.Input(shape=(), dtype="string")
    ids = tokens(text)
    embeddings = keras.layers.Embedding(tokens.vocabulary_size(), 32)(ids)
    # Pass the padding mask directly to both LSTM directions.
    mask = keras.ops.not_equal(ids, 0)
    encoded = FinalStateBiLSTM(FinalStateLSTM(24))(embeddings, mask=mask)
    encoder = keras.Model(text, encoded)
    a, b = [keras.Input(shape=(), dtype="string") for _ in range(2)]
    cosine = keras.layers.Dot(axes=1, normalize=True)([encoder(a), encoder(b)])
    siamese = keras.Model([a, b], cosine)
    siamese.compile(optimizer="adam", loss="mse")
    siamese.fit([tf.constant(left), tf.constant(right)],
                np.asarray(targets, dtype="float32")[:, None],
                epochs=epochs, batch_size=64)
    path.parent.mkdir(exist_ok=True, parents=True)
    encoder.save(path)
    _encoder.cache_clear()


def train():
    from database import db
    from src.rank import job_text, profile_text

    profiles = {r["resume_id"]: r for r in db.resumes()}
    jobs = {j["job_id"]: j for j in db.jobs()}
    pairs = training_pairs(profiles, jobs, db.relevant())
    fit([profile_text(profiles[r]) for r, _, _ in pairs],
        [job_text(jobs[j]) for _, j, _ in pairs],
        [y for _, _, y in pairs])


@lru_cache(maxsize=2)
def _encoder(name):
    if name == "torch":
        from sentence_transformers import SentenceTransformer

        local = MODEL.parents[1] / "pytorch/minilm"
        default = (str(local) if (local / "model.safetensors").exists()
                   else "sentence-transformers/all-MiniLM-L6-v2")
        model = SentenceTransformer(os.getenv("CAREERLENS_MODEL", default),
                                    backend="torch")
        return lambda texts: model.encode(texts, show_progress_bar=False)
    if name == "tensorflow":
        if not MODEL.exists():
            raise FileNotFoundError("Train first with python -m src.neural")
        import tensorflow as tf

        from src import tf_layers  # Register saved layer types.

        model = tf.keras.models.load_model(MODEL, compile=False)
        return lambda texts: np.concatenate([
            model(tf.constant(texts[i:i + 128]), training=False).numpy()
            for i in range(0, len(texts), 128)
        ])
    raise ValueError(f"Unknown neural encoder {name}")


def scorer(name, texts):
    """Cache normalized job vectors in this closure and embed only new queries."""
    encode = _encoder(name)

    def normalized(batch):
        x = np.asarray(encode(batch), dtype=np.float32)
        return x / np.maximum(np.linalg.norm(x, axis=1, keepdims=True), 1e-12)

    jobs = normalized(list(texts))
    return lambda query: jobs @ normalized([query])[0]


if __name__ == "__main__":
    train()
