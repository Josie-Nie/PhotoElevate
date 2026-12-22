import unittest
import tempfile
from pathlib import Path
import numpy as np
from PIL import Image
import torch

from src.photoelevate.inference import Enhancer, ResidualUNet


class TestInference(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        model = ResidualUNet(4)
        with torch.no_grad():
            model.correction.bias.fill_(0.2)
        with tempfile.TemporaryDirectory() as tmp:
            file = Path(tmp) / "model.pt"
            torch.save({"model":model.state_dict(),"config":{"width":4}},file)
            cls.engine = Enhancer(file, "cpu")

    def test_strength(self):
        x = np.full((17, 31, 3), 30, np.uint8)
        np.testing.assert_array_equal(self.engine.predict(x, 0), x)
        np.testing.assert_array_equal(self.engine.predict(x, 1), x+51)
        np.testing.assert_array_equal(self.engine.predict(x, .4), x+20)
        with self.assertRaises(ValueError):
            self.engine.predict(x, 1.2)

    def test_tile_and_mode(self):
        pred = self.engine.enhance(Image.new("L", (1029, 45), 20))
        self.assertEqual(pred.mode, "RGB")
        self.assertEqual(pred.size, (1029,45))
        self.assertTrue(np.all(np.array(pred)==71))
