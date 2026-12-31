import tempfile
import unittest
from pathlib import Path
import cv2 as cv
import numpy as np
from analyze import analyze, platforms, spans

here=Path(__file__).resolve().parent

class Surfaces(unittest.TestCase):
    def setUp(self):
        self.wall=np.zeros((400,640),np.uint8)
        self.depth=np.zeros_like(self.wall,dtype='f')
        self.table=self.wall.copy()
        self.table[210:243,50:550]=1
        self.table[240:360,60:77]=1
        self.table[240:360,520:537]=1

    def find(self,items):
        return platforms([({'kind':k,'confidence':p},mask) for k,p,mask in items],
                         self.wall,self.depth,140)

    def test_non_support(self):
        self.assertFalse(self.find([]))
        self.assertFalse(self.find([(72,.94,self.table)]))
        self.assertFalse(self.find([(67,.33,self.table)]))
        self.assertFalse(self.find([(67,.9,np.roll(self.table,-200,axis=0))]))
        self.assertEqual(spans(np.array([1,0,0,1,1])).tolist(),[[0,1],[3,5]])

    def test_obstacle(self):
        block=self.wall.copy()
        block[170:221,260:365]=1
        p=self.find([(67,.94,self.table),(47,.9,block)])[0]
        self.assertTrue(210<=p['y']<243)
        self.assertTrue(p['right']<=260 or p['left']>=365)

    def test_depth_break(self):
        self.depth[:,300:]=1
        self.assertFalse(self.find([(67,.91,self.table)]))

    def chair(self):
        mask=self.wall.copy()
        mask[85:250,175:390]=1
        mask[250:355,180:194]=1
        mask[250:355,370:384]=1
        return mask

    def test_back_only(self):
        # An isolated chair back can have a very convincing horizontal seam.
        back=self.wall.copy()
        back[105:283,280:410]=1
        self.wall[199:205,280:410]=255
        self.assertFalse(self.find([(62,.99,back)]))
        self.depth[:]=np.linspace(0,1,400)[:,None]
        self.assertFalse(self.find([(62,.99,back)]))
        self.assertFalse(self.find([(62,.99,self.chair())]))

    def test_seat_and_occupants(self):
        chair=self.chair()
        self.depth[:]=np.clip((np.arange(400)[:,None]-202)*.004,0,.21)
        free=self.find([(62,.9,chair)])
        self.assertEqual(len(free),1)
        self.assertTrue(202<=free[0]['y']<250)
        person=self.wall.copy()
        person[40:215,235:330]=1
        for kind in [1,17,18]:
            self.assertFalse(self.find([(62,.9,chair & (1-person)),(kind,.85,person)]))
        self.assertTrue(self.find([(62,.9,chair),(1,.85,np.roll(person,260,axis=1))]))

    def test_vertical_drop_strips(self):
        block=self.wall.copy()
        block[155:232,255:315]=1
        items=[(dict(kind=67,confidence=.31,verified=True),self.table),
               (dict(kind=47,confidence=.89),block)]
        bands=[]
        platforms(items,self.wall,self.depth,140,bands)
        self.assertTrue(bands)
        for b in bands:
            self.assertTrue(210<=b['y']<243)
            if b['y']<232:self.assertTrue(b['right']<=255 or b['left']>=315)
        self.assertFalse(self.find([(67,.31,self.table)]))

    def test_integration(self):
        root=here.parent/'Build/vision'
        with tempfile.TemporaryDirectory() as tmp:
            folder=Path(tmp)
            m=analyze(root,cv.imread(str(here/'sample.jpg')),212,folder)
            self.assertEqual(m['scene'],'Гостиная')
            self.assertEqual(np.shape(m['proximity']),(40,64))
            self.assertTrue(m['bands'])
            self.assertEqual({m['objects'][p['index']]['kind'] for p in m['spots']},{63,67})
            self.assertTrue((folder/'depth.png').is_file())
            for p in m['spots']:
                self.assertLess(p['left'],p['landing'])
                self.assertGreater(p['right'],p['landing'])
            m=analyze(root,np.full((640,960,3),168,np.uint8),144,folder)
            self.assertFalse(m['spots'])

if __name__=='__main__':unittest.main()
