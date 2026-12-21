import unittest
import numpy as np
from src.photoelevate.baselines import enhance, quality, ranking, ranks, crop_scores


class Baselines(unittest.TestCase):
    def test_rgb(self):
        a = np.zeros((16, 16, 3), np.uint8)
        self.assertEqual(quality(a, a), dict(psnr=float("inf"), ssim=1., mae=0.))
        q = quality(a, a+255)
        self.assertEqual(q["mae"], 1)
        self.assertEqual(q["psnr"], 0)
        self.assertAlmostEqual(q["ssim"], .0001/1.0001)
        self.assertTrue((enhance(a+250, "Brightness", 20) == 255).all())

    def test_order(self):
        m = np.arange(20)
        self.assertAlmostEqual(ranking(m, -m)["srcc"], -1)
        self.assertEqual(ranking(m)["hit5"], .25)
        self.assertEqual(ranking(m, m)["mos"], 19)
        self.assertEqual(ranking(m, np.zeros(20))["mos"], 9.5)
        np.testing.assert_equal(ranks([2, 1, 2]), [2.5, 1, 2.5])
        m[14] = 15
        self.assertAlmostEqual(ranking(m)["hit5"], .3)

    def test_center(self):
        scores = crop_scores(np.zeros((100, 200, 3), np.uint8),
                             np.array([[0, 0, 100, 50], [50, 25, 150, 75]]))
        self.assertEqual(scores["Center"].argmax(), 1)
