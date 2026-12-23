import unittest
import numpy as np
from PIL import Image
from scripts.run_web import settings
from src.photoelevate.adaptive import LOOKS,finish


class Looks(unittest.TestCase):
    def test_modes(self):
        pixels = np.random.default_rng(8).integers(1,255,(530,100,3),dtype=np.uint8)
        photo = Image.fromarray(pixels)
        outputs = set()
        for look in LOOKS:
            self.assertIs(finish(photo,0,look=look),photo)
            output = finish(photo,.8,look=look)
            self.assertEqual(photo.size,output.size)
            self.assertTrue(all(lo>0 and hi<255 for lo,hi in output.getextrema()))
            outputs.add(output.tobytes())
        self.assertEqual(len(outputs),6)
        self.assertEqual(finish(photo).tobytes(),finish(photo,look="natural").tobytes())

    def test_api(self):
        q = "crop=auto&light=1&strength=80&style=recompose&protect=1&clarity=enhanced"
        for look in LOOKS:
            opts = settings(q+"&look="+look)
            self.assertEqual(opts["crop_style"],"recompose")
            self.assertEqual(opts["look"],look)
        for bad in ["", "bad", "night&look=natural"]:
            with self.assertRaises(ValueError):
                settings("crop=auto&light=1&strength=80&look="+bad)

    def test_tone(self):
        mid = Image.new("RGB",(64,64),(84,107,149))
        def pixel(style):
            return np.array(finish(mid,look=style).getpixel((0,0)))
        self.assertGreater(np.ptp(pixel("vivid")),np.ptp(pixel("natural")))
        self.assertGreater(pixel("portrait")[0],pixel("landscape")[0])
        for v,sign in [(38,1),(221,-1)]:
            image = Image.new("RGB",(64,64),(v,)*3)
            self.assertGreater(sign*(np.asarray(finish(image,look="night")).mean() -
                                     np.asarray(finish(image)).mean()),0)
