import unittest
import numpy as np
from vegetation import ndvi, read, DEST, MAP, SUMMER, Image, rio, json


class Vegetation(unittest.TestCase):
    def test_scale_and_mask(self):
        red=np.full(9,10000,'uint16')
        red[-1]=0
        nir=np.full(9,20000,'uint16')
        result=ndvi(red,nir,np.array([64,8,128,32,0,0,0,16,0]),np.array([0,0,0,0,8,16,2048,0,0]))
        self.assertAlmostEqual(float(result[0]),(.35-.075)/(.35+.075),5)
        self.assertTrue(np.isnan(result[1:]).all())

    def test_canopy(self):
        c=read(DEST/'canopy-2021.tif')
        np.testing.assert_array_equal(c,np.asarray(Image.open(MAP/'canopy.png')))
        self.assertTrue(((c<=100)|(c==255)).all())
        self.assertTrue((c==0).any())
        self.assertTrue(((c>=40)&(c<=100)).any())
        self.assertTrue((c[read(SUMMER/'persistence.tif')==255]==255).all())

    def test_annual_maps(self):
        meta=json.loads((DEST/'summary.json').read_text())
        self.assertEqual(json.loads((MAP/'vegetation.js').read_text().split('=',1)[1].strip(';\n')),meta)
        self.assertEqual(len(meta['years']),4)
        for row in meta['years']:
            y=str(row['year'])
            with rio.open(DEST/(y+'-ndvi.tif')) as src, rio.open(SUMMER/(y+'.tif')) as heat:
                self.assertEqual((src.crs,src.transform,src.shape),(heat.crs,heat.transform,heat.shape))
                a=src.read(1)
                t=heat.read(1)
            counts=read(DEST/(y+'-observations.tif'))
            img=np.asarray(Image.open(MAP/(y+'-ndvi.png')))
            ok=(counts>=3)&(counts<255)
            np.testing.assert_array_equal(counts,img[:,:,1])
            np.testing.assert_array_equal(ok,a!=-9999)
            np.testing.assert_array_equal(ok,img[:,:,0]!=255)
            self.assertLessEqual(float(abs(a[ok]).max()),1)
            self.assertLess(float(abs(img[:,:,0][ok]/100-1-a[ok]).max()),.00501)
            self.assertEqual(int(ok.sum()),row['valid'])
            c=read(DEST/'canopy-2021.tif')
            for key,group in [('low',c<10),('high',(c>=40)&(c<=100))]:
                sample=t[ok & (t!=-9999) & group]
                self.assertEqual(sample.size,row[key]['pixels'])
                self.assertEqual(round(float(np.median(sample)),2),row[key]['medianC'])
