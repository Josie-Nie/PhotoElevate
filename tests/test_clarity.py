import unittest
import numpy as np
from PIL import Image
from src.photoelevate.clarity import enhance_clarity
from scripts.run_web import settings


class ClarityTests(unittest.TestCase):
    def test_flat_and_size(self):
        for size, expected in [((320,240),(640,480)), ((1536,1024),(2048,1365)),
                               ((400,2100),(400,2100))]:
            source = Image.new("RGB",size,(50,110,240))
            out = enhance_clarity(source)
            self.assertEqual(out.size,expected)
            self.assertEqual(out.getpixel((0,0)),(50,110,240))
            self.assertEqual(out.getextrema(),source.getextrema())

    def test_detail_and_strip_boundaries(self):
        ramp = np.repeat(np.array([70,70,70,90,155,175,175,175],np.uint8),3)
        a = np.tile(ramp,(2100,5))
        source = Image.fromarray(a).convert("RGB")
        out = np.asarray(enhance_clarity(source)).astype(int)
        self.assertTrue(np.all(out==out[0]))
        self.assertTrue(np.any(out[:,:,0]!=a))
        self.assertLessEqual(np.abs(out[:,:,0]-a).max(),9)

    def test_options(self):
        base = "crop=off&light=0&strength=80"
        self.assertEqual(settings(base+"&clarity=enhanced")["clarity"],"enhanced")
        with self.assertRaises(ValueError):
            settings(base+"&clarity=invalid")
