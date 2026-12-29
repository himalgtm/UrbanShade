import unittest,json
from pathlib import Path
import rasterio
import numpy as np
from PIL import Image
p=Path('results/summer')
def read(name):
    with rasterio.open(p/(name+'.tif')) as src:
        return src.read(1)
class Summer(unittest.TestCase):
    def test_display_and_persistence(self):
        meta=json.loads((p/'summary.json').read_text())
        self.assertEqual(sum(len(y['dates']) for y in meta['years']),20)
        masks=[]
        for y in meta['years']:
            name=str(y['year'])
            a=read(name)
            n=read(name+'-count')
            valid=a!=-9999
            np.testing.assert_array_equal(valid,(n>=3)&(n!=255))
            rgb=np.asarray(Image.open('docs/'+name+'.png'))
            np.testing.assert_array_equal(rgb[:,:,1],n)
            self.assertLessEqual(np.max(abs(rgb[:,:,0][valid]/4+10-a[valid])),.12501)
            masks.append((valid,a>=np.percentile(a[valid],90)))
        hot=np.sum([m[1] for m in masks],axis=0)
        hot[~np.logical_and.reduce([m[0] for m in masks])]=255
        np.testing.assert_array_equal(hot,read('persistence'))
        np.testing.assert_array_equal(hot,np.asarray(Image.open('docs/repeat.png')))
