import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import numpy as np
import torch

from src.photoelevate import crop_training as engine
from src.photoelevate.cropping import CropHead


class CropTests(unittest.TestCase):
    @torch.inference_mode()
    def test_feature_order(self):
        x = torch.rand(10, 512)
        geo = torch.rand(10, 5)
        a, b = CropHead("visual").eval(), CropHead("geometry").eval()
        torch.testing.assert_close(a(x), a(x, geo))
        torch.testing.assert_close(b.inputs(x, geo)[:, 512:], geo)
        with self.assertRaises(ValueError):
            b(x)

    def test_group_metrics(self):
        y = np.r_[np.arange(10), np.arange(20)]
        p = np.r_[np.arange(10), -np.arange(20)]
        groups = {"a": range(10), "b": range(10, 30)}
        m = engine.evaluate(y, p, groups)
        self.assertAlmostEqual(m["srcc"], 0)
        self.assertEqual(m["hit5"], .5)
        self.assertEqual(m["hit10"], .5)
        self.assertEqual(m["mos"], 4.5)
        self.assertEqual(engine.evaluate(y, np.zeros_like(y), groups)["undefined"], 2)
        with self.assertRaises(ValueError):
            engine.signature("test")

    def test_cache_and_restore(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            a = CropHead("geometry")
            opt = torch.optim.AdamW(a.parameters())
            state = dict(head=a.state_dict(), optimizer=opt.state_dict(), history=[], config={})
            engine.atomic_save(state, folder / "last.pt")
            b = CropHead("geometry")
            engine.restore(folder, {}, b, torch.optim.AdamW(b.parameters()))
            torch.testing.assert_close(a.state_dict(), b.state_dict())
            with self.assertRaises(ValueError):
                engine.restore(folder, {"variant":"visual"}, b, opt)
            with patch.object(engine, "CACHE", folder), patch.object(engine, "GAIC") as dataset, \
                    patch.object(engine, "signature", return_value="mock"):
                ds = dataset.return_value
                ds.__len__.return_value = 1
                ds.rows = np.array([[1,100,80,10,20,60,60,3.5]])
                ds.groups = {"1":range(1)}
                torch.save(dict(features=torch.ones(1,512), signature="mock"), folder/"val.pt")
                _, geo, mos, _ = engine.load_cache("val")
                torch.testing.assert_close(geo, torch.tensor([[.1,.25,.5,.5,.25]]))
                self.assertEqual(mos.item(), 3.5)

    def test_safe_entry(self):
        from scripts import train_cropping as cli
        with patch.object(cli,"fit") as fit, patch.object(cli,"extract") as extract, \
                patch.object(cli,"check") as check, patch("sys.argv", ["check"]):
            cli.main()
            check.assert_called_once()
            fit.assert_not_called()
            extract.assert_not_called()
