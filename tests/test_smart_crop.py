import unittest
from unittest.mock import Mock
import numpy as np
from PIL import Image
from src.photoelevate.crop_score import largest_area, geometry
from src.photoelevate.smart_crop import SmartCropper, candidates, RATIOS
from src.photoelevate.baselines import ranking


class InferenceTests(unittest.TestCase):
    def test_pixels_and_ties(self):
        boxes = [(0,0,40,20),(2,3,22,43)] + [(0,0,1,1)]*8
        scores = largest_area(boxes)
        self.assertEqual(ranking(np.arange(10),scores)["mos"],.5)
        np.testing.assert_allclose(geometry(boxes,(100,50))[1],[.02,.06,.2,.8,.16])

    def test_grids(self):
        for size in [(501,321),(319,789),(16,16)]:
            for ratio in ["auto",*RATIOS]:
                boxes = candidates(size, ratio)
                self.assertTrue(boxes)
                self.assertEqual(len(set(boxes)),len(boxes))
                for x,y,r,b in boxes:
                    self.assertTrue(0<=x<r<=size[0] and 0<=y<b<=size[1])
                    if ratio!="auto":
                        a,c=RATIOS[ratio]
                        self.assertEqual((r-x)*c,(b-y)*a)

    def test_source_and_winner(self):
        engine = SmartCropper.__new__(SmartCropper)
        engine.variant = "geometry"
        engine.scorer = Mock()
        engine.scorer.score.side_effect=lambda im,boxes: ({"geometry":np.arange(len(boxes))},{})
        photo = Image.new("RGB",(300,241))
        self.assertEqual(engine.crop(photo,"original").size,photo.size)
        engine.scorer.score.assert_not_called()
        self.assertEqual(engine.recommend(photo).box,candidates(photo.size)[-1])

