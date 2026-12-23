import unittest
import numpy as np
from PIL import Image
from src.photoelevate.adaptive import finish


class AdaptiveTests(unittest.TestCase):
    def test_off_and_endpoints(self):
        for color in [0,255]:
            image = Image.new("RGB",(32,48),(color,)*3)
            self.assertEqual(image.tobytes(),finish(image).tobytes())
        self.assertIs(finish(image,0),image)
        with self.assertRaises(ValueError):
            finish(image,1.01)

    def test_tone(self):
        ramp = np.tile(np.arange(256,dtype=np.uint8),(600,1))
        photo = Image.fromarray(ramp).convert("RGB")
        out = np.asarray(finish(photo))
        self.assertEqual(out.shape,(600,256,3))
        self.assertTrue(np.all(out==out[0]))
        self.assertTrue(np.all(out[:,:,0]==out[:,:,2]))
        self.assertGreater(out[0,45,0],45)
        self.assertLess(out[0,229,0],229)

    def test_strength_and_color(self):
        photo = Image.new("RGB",(200,128),(60,85,110))
        vals = [np.asarray(finish(photo,s))[0,0].astype(int) for s in (0,.4,.8,1)]
        self.assertTrue(np.all(np.diff([a.mean() for a in vals])>0))
        self.assertGreater(np.ptp(vals[-1]),np.ptp(vals[0]))

    def test_texture_and_range(self):
        src = np.random.default_rng(9).integers(1,255,(515,80,3),dtype=np.uint8)
        image = Image.fromarray(src)
        out = np.asarray(finish(image,1))
        self.assertGreater(out.min(),0)
        self.assertLess(out.max(),255)
        self.assertFalse(np.array_equal(out,np.asarray(finish(image,1,detail=False))))
