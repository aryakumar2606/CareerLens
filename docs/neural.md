# Two ways to score meaning

Run from the repository root with the project environment active. Install
TensorFlow (2.20+), PyTorch (2.6+) and sentence-transformers (5+) for both
experiments. Build the full database first. Then run:

```sh
python -m src.neural
python -m unittest discover -s tests -p test_neural.py
```

Training overwrites models/tensorflow/encoder.keras. Restart running services
after retraining. Set TEST_MINILM=1 to include a real PyTorch inference check.
The loader uses a pre-staged models/pytorch/minilm snapshot when present. Otherwise the first MiniLM request downloads sentence-transformers/all-MiniLM-L6-v2
from Hugging Face. Set CAREERLENS_MODEL to a local SentenceTransformer directory
for offline use. A different checkpoint changes the experiment.

## Walkthrough

1. In src/neural.py, train reads the database and training_pairs samples up to
   4,000 profiles with numeric IDs at least 2,000. Each yields one listed job
   and one random unlisted job. The seed is 42. Reserve IDs below 2,000 for
   evaluation. Job IDs may recur across partitions, so this tests new candidates
   against a familiar catalog. Unlisted pairs can be false negatives.
2. src.rank renders the same features for training and inference. fit learns
   a lowercase vocabulary on training texts only. It keeps punctuation so C++
   survives, though Python and Python, can become different tokens. Texts are
   padded or truncated to 48 tokens. Each token gets a learned 32-value embedding.
3. One bidirectional LSTM reads the sequence in both directions with 24 units
   each. Both branches share the encoder. A normalized dot product compares
   their 48-value representations. Adam minimizes mean squared distance between
   cosine and the 0/1 label over three epochs. Only the reusable encoder is saved.
4. Alternatively, _encoder loads pretrained MiniLM on the PyTorch backend.
   Its contextual embeddings can relate different wording without local labels.
   It has no CareerLens-specific fine-tuning. Long inputs can be truncated.
5. scorer normalizes each vector to unit length and holds the job matrix for
   reuse. Call the returned function with a profile string to get one cosine
   per job in input order. A zero vector yields zero similarities. Rebuild the
   scorer if the catalog changes.

## Interview prompts

**Why share weights?** Comparable texts map into one space, and the same model
can encode a new candidate independently of every job. A cross-encoder could
model detailed interactions but would run once per pair.

**Does 0.8 mean an 80% chance of hiring?** No. Cosine measures alignment.
Training labels describe synthetic relevance and the sampled class balance
differs from real hiring. Calibration would require separate outcome data.

**How would you improve the baseline?** Compare against lexical retrieval on
the same held-out candidates. Inspect high-scoring false positives. If adjacent
roles are confused, try verified hard negatives from the same industry and
select settings on a separate validation split.

## Observed run

On Windows with Python 3.13.1, TensorFlow 2.22 and Keras 3.16 completed three epochs on 8,000 pairs. Final training MSE was 0.0547. This is training loss, not retrieval accuracy. The original Keras run issued mask propagation warnings. The current model passes the timestep mask explicitly, declares no output mask on the final vectors, and has a padding invariance regression test. PyTorch 2.16 and sentence-transformers 6.3 loaded all-MiniLM-L6-v2 locally.

Re-ranking raised BiLSTM hits from 13 to 21 and reduced MiniLM hits from 18 to 15. The weights are heuristics and may suppress useful semantic matches. Hybrid remains the default because it found 20 hits with much lower warm latency. A one-hit difference on 100 profiles does not establish superiority. Some timing runs overlapped other local workloads.
