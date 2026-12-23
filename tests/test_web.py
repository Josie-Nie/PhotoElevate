import unittest
from io import BytesIO

from PIL import Image
from scripts.run_web import decode, settings, manual_box


class WebTests(unittest.TestCase):
    def test_controls(self):
        self.assertEqual(settings("crop=auto&light=1&strength=80"),
                         dict(smart_crop=True, aspect_ratio="auto", enhancement=True, strength=.8,
                              crop_style="conservative", protect=True, clarity="original", look="natural"))
        self.assertFalse(settings("crop=off&light=1&strength=40")["smart_crop"])
        self.assertFalse(settings("crop=9%3A16&light=0&strength=100")["enhancement"])
        for bad in ("crop=auto&light=1&strength=101", "crop=invalid&light=1&strength=90",
                    "crop=auto&light=1", "crop=off&light=3&strength=20"):
            with self.assertRaises(ValueError):
                settings(bad)

    def test_manual_box(self):
        self.assertEqual(manual_box("0,4,32,20",(32,24)),(0,4,32,20))
        for raw in ("1,1,31", "-1,1,20,20", "0,0,33,20", "1,2,14,25",
                    "20,2,14,21", "0,0,7,20", "0,0,20,7", "0,0,8.5,12"):
            with self.assertRaises(ValueError):
                manual_box(raw,(32,24))

    def test_decode(self):
        for size in [(16, 80), (48, 64)]:
            buf = BytesIO()
            Image.new("RGB", size).save(buf, "PNG")
            if size[0] < 32:
                with self.assertRaises(ValueError):
                    decode(buf.getvalue())
            else:
                self.assertEqual(decode(buf.getvalue()).size, size)
        with self.assertRaises(OSError):
            decode(b"invalid image")
