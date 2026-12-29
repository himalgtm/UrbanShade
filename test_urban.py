import unittest, csv, json
import numpy as np
import rasterio
from urban import temperature, OUT

class Pilot(unittest.TestCase):
    def test_mask(self):
        flags=np.array([1,2,4,8,16,32,128,64,0,0])
        dn=np.full(10,45000)
        dn[-1]=0
        inside=np.ones(10,bool)
        inside[-2]=False
        self.assertEqual(np.where(np.isfinite(temperature(dn,flags,inside)))[0].tolist(),[7])

    def test_scale(self):
        self.assertAlmostEqual(float(temperature(np.array(45000),np.array(64),True)),29.6609,4)

    def test_catalog(self):
        with (OUT/'scenes.csv').open() as stream:
            rows=list(csv.DictReader(stream))
        self.assertEqual(len(set(r['date'] for r in rows)),len(rows))
        self.assertEqual(set(r['date'][:4] for r in rows),set(map(str,range(2022,2026))))
        for row in rows:
            self.assertIn(row['date'][5:7],['06','07','08'])
            self.assertTrue(row['ST_B10'].endswith('_ST_B10.TIF'))

    def test_raster(self):
        s=json.loads((OUT/'2025-07-31.json').read_text())
        with rasterio.open(OUT/'2025-07-31.tif') as src:
            self.assertEqual(src.crs.to_epsg(),32614)
            self.assertEqual(src.res,(30,30))
            values=src.read(1,masked=True).compressed()
            self.assertEqual(len(values),s['retained_pixels'])
            self.assertAlmostEqual(np.median(values),s['p05_median_p95_C'][1],2)
