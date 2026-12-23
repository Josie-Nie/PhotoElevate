import unittest
from PIL import Image
import numpy as np
from src.photoelevate.protection import coverage, expanded, adjust, STYLES
from src.photoelevate.smart_crop import candidates, RATIOS
from scripts.run_web import settings


class PolicyTests(unittest.TestCase):
    def test_subject_and_margin(self):
        area = np.array([.92, .93, 1])
        mass = np.array([.5, .96, 1])
        scores = [4.5, 4.2, 4]
        self.assertEqual(adjust(scores,area,mass,"conservative").argmax(),1)
        self.assertEqual(adjust(scores,area,mass,"conservative",False).argmax(),0)
        self.assertEqual(adjust([4,4.05,4],area,mass,"conservative").argmax(),2)

    def test_ratio_and_reach(self):
        size = 320,240
        photo = Image.new("RGB",size)
        photo.paste("white",(300,80,320,160))
        for ratio,(a,b) in RATIOS.items():
            boxes = expanded(size,ratio,candidates(size,ratio))
            self.assertTrue(all((r-x)*b==(d-y)*a for x,y,r,d in boxes))
            area,mass = coverage(photo,boxes)
            for style,(floor,*_) in STYLES.items():
                idx = adjust(np.zeros(len(boxes)),area,mass,style,fixed=True).argmax()
                self.assertGreaterEqual(area[idx],floor*area.max()-1e-9)
        boxes = [(0,0,260,240),(60,0,320,240),(0,0,320,240)]
        _,mass = coverage(photo,boxes)
        self.assertGreater(mass[1],mass[0])
        self.assertAlmostEqual(mass[2],1)

    def test_settings(self):
        base = "crop=auto&light=1&strength=80"
        self.assertFalse(settings(base+"&style=bold&protect=0")["protect"])
        with self.assertRaises(ValueError):
            settings(base+"&style=bad")

