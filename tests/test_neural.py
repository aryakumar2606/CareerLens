import importlib.util
import os
import unittest
from unittest.mock import patch

import numpy as np

from src import neural


class NeuralTests(unittest.TestCase):
    def test_partition(self):
        profiles = ["R_001999", "R_002000"]
        labels = dict.fromkeys(profiles, {"A"})
        pairs = neural.training_pairs(profiles, ["A", "B"], labels)
        self.assertEqual(pairs, [("R_002000", "A", 1), ("R_002000", "B", 0)])

    def test_cached_cosine(self):
        with patch.object(neural, "_encoder", return_value=lambda x: x):
            score = neural.scorer("mock", [[2, 0], [0, 0], [0, 1]])
            np.testing.assert_allclose(score([3, 0]), [1, 0, 0])

    @unittest.skipUnless(importlib.util.find_spec("tensorflow"), "optional TensorFlow")
    def test_tensorflow(self):
        import tempfile
        from pathlib import Path

        with tempfile.TemporaryDirectory() as tmp, patch.object(
            neural, "MODEL", Path(tmp) / "encoder.keras"
        ):
            neural.fit(["python", "python"], ["python", "sales"], [1, 0],
                       neural.MODEL, epochs=1)
            score = neural.scorer("tensorflow", ["python", "sales"])
            self.assertAlmostEqual(float(score("python")[0]), 1., places=5)
            neural._encoder.cache_clear()

    @unittest.skipUnless(os.getenv("TEST_MINILM") == "1", "opt in to model download")
    def test_torch(self):
        score = neural.scorer("torch", ["Python scripts", "car sales"])
        self.assertAlmostEqual(float(score("Python scripts")[0]), 1., places=5)
