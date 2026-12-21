import unittest
import torch
from src.photoelevate.enhancement import ResidualUNet, EnhancementLoss
from src.photoelevate.baselines import quality


class EnhancementTests(unittest.TestCase):
    @torch.inference_mode()
    def test_native_shape_and_identity(self):
        model = ResidualUNet(4).eval()
        x = torch.rand(2, 3, 33, 49)
        torch.testing.assert_close(model(x), x, rtol=0, atol=0)

    @torch.inference_mode()
    def test_objectives(self):
        x, y = torch.zeros(1, 3, 16, 16), torch.ones(1, 3, 16, 16)
        self.assertEqual(EnhancementLoss()(x, y).item(), 1)
        self.assertEqual(EnhancementLoss(.2)(x, x).item(), 0)
        self.assertAlmostEqual(EnhancementLoss(.2)(x, y).item(), 1 + .2/1.0001, places=5)

    @torch.inference_mode()
    def test_ssim_against_baseline(self):
        g = torch.Generator().manual_seed(5910)
        a, b = torch.randint(0, 256, (2, 1, 3, 32, 40), dtype=torch.uint8, generator=g)
        reference = quality(*(t[0].permute(1, 2, 0).numpy() for t in (a, b)))
        score = EnhancementLoss().ssim(a/255, b/255)
        self.assertAlmostEqual(score.item(), reference["ssim"], places=5)
