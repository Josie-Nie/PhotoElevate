import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path
from unittest.mock import patch

import torch
from src.photoelevate import training as engine


class TrainingUtilities(unittest.TestCase):
    def test_round_trip_without_updates(self):
        model = engine.ResidualUNet(4).eval()
        optimizer = torch.optim.AdamW(model.parameters())
        scaler = torch.amp.GradScaler("cuda", enabled=False)
        cfg = {"width": 4}
        history = [dict(epoch=1, train_loss=.2, val_loss=.3, psnr=18., ssim=.7)]
        with tempfile.TemporaryDirectory() as d:
            folder = Path(d)
            path = folder / "test.pt"
            engine.atomic_save(dict(config=cfg, history=history, model=model.state_dict(),
                                    optimizer=optimizer.state_dict(), scaler=scaler.state_dict()), path)
            other = engine.ResidualUNet(4).eval()
            opt = torch.optim.AdamW(other.parameters())
            self.assertEqual(engine.restore(path, cfg, other, opt, scaler), history)
            for a, b in zip(model.parameters(), other.parameters()):
                torch.testing.assert_close(a, b)
            with self.assertRaises(ValueError):
                engine.restore(path, {}, other, opt, scaler)
            engine.reports(folder, history)
            ET.parse(folder / "curves.svg")
            self.assertIn("val_loss", (folder / "metrics.csv").read_text())

    def test_default_mode_and_incomplete_flags(self):
        from scripts import train_enhancement as cli
        with patch.object(cli, "train") as run, patch.object(cli, "check") as check, \
                patch.object(torch.cuda, "is_available", return_value=True), \
                patch.object(torch.cuda, "get_device_name", return_value="mock"), \
                patch("sys.argv", ["check"]), patch("sys.stderr"), patch("sys.stdout"):
            cli.main()
            check.assert_called_once()
            with patch("sys.argv", ["check", "--resume"]), self.assertRaises(SystemExit):
                cli.main()
            run.assert_not_called()

    def test_existing_run(self):
        with tempfile.TemporaryDirectory() as directory:
            folder = Path(directory)
            engine.check_run_folder(folder, False)
            with self.assertRaises(FileNotFoundError):
                engine.check_run_folder(folder, True)
            (folder / "best.pt").touch()
            with self.assertRaises(FileExistsError):
                engine.check_run_folder(folder, False)
            (folder / "last.pt").touch()
            engine.check_run_folder(folder, True)
