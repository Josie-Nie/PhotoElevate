import unittest
from unittest.mock import Mock
from PIL import Image
import numpy as np
from src.photoelevate.detection import Subject
from src.photoelevate.recompose import proposals, overlap, rule_score, select
from src.photoelevate.smart_crop import SmartCropper, RATIOS
from scripts.run_web import settings


class RecomposeTests(unittest.TestCase):
    def setUp(self):
        self.image = Image.new("RGB",(1024,1536))
        self.main = Subject((390,575,450,750),.97,1)
        self.other = Subject((750,570,850,795),.99,1)
        self.scorer = Mock()
        self.scorer.score.side_effect = lambda im,boxes: ({"geometry":np.ones(len(boxes))},{})

    def test_proposals(self):
        for ratio,(a,d) in RATIOS.items():
            boxes = proposals(self.image.size,self.main,ratio,RATIOS)
            self.assertTrue(boxes)
            for x,y,r,b in boxes:
                self.assertTrue(0<=x<r<=1024 and 0<=y<b<=1536)
                self.assertEqual((r-x)*d,(b-y)*a)

    def test_protected(self):
        self.assertIsNone(rule_score((420,300,950,1120),self.main,[],self.image.size,True))
        box,_,n = select(self.image,[self.main,self.other],"3:4",RATIOS,True,self.scorer,"geometry")
        self.assertLessEqual(n,64)
        # Either isolated person is valid without an explicit user target.
        self.assertEqual(sorted(overlap(box,s.box) for s in (self.main,self.other)),[0,1])
        group = [self.main,self.other,Subject((860,570,922,795),.98,1)]
        single,_,_ = select(self.image,group,"3:4",RATIOS,True,self.scorer,"geometry")
        self.assertEqual([overlap(single,s.box) for s in group],[1,0,0])
        self.assertEqual(settings("crop=3%3A4&style=recompose&light=0&strength=80")["crop_style"],"recompose")

    def test_fallback(self):
        model = SmartCropper.__new__(SmartCropper)
        model.detector = Mock(return_value=[])
        model.scorer,model.variant = self.scorer,"geometry"
        self.assertIn("Smart Crop",model.recommend(self.image,style="recompose").note)
        model.detector.return_value = [Subject((0,0,1024,1536),.99,1)]
        result=model.recommend(self.image,"16:9","recompose")
        self.assertEqual(result.image.size,self.image.size)
        self.assertIn("No safe crop",result.note)
