import json
import unittest
from pathlib import Path
import numpy as np
from shapely.geometry import box, Polygon, Point, shape
from spatial import analyze, bh, weights, ROOT


class Spatial(unittest.TestCase):
    def test_corner(self):
        q,r=weights([box(0,0,1,1),box(1,1,2,2),box(1,0,2,1)])
        self.assertEqual(q.sum(),6)
        self.assertEqual(r.sum(),4)
        self.assertTrue((q==q.T).all() and not q.diagonal().any())

    def test_correction(self):
        np.testing.assert_allclose(bh([.04,.001,.009,.9]),[.16/3,.004,.018,.9])

    def test_chain(self):
        w=np.eye(4,k=1)+np.eye(4,k=-1)
        result,rows=analyze([1,2,3,4],w,99)
        self.assertAlmostEqual(result['moran'],1/3,places=5)
        self.assertAlmostEqual(rows[0]['gi_z'],-2/np.sqrt(5/3),places=4)
        self.assertEqual((result,rows),analyze([1,2,3,4],w,99))
        with self.assertRaises(ValueError):
            analyze([1,1,1,1],w,99)

    def test_results(self):
        features=json.loads((ROOT/'clusters.geojson').read_text())['features']
        data=json.loads(Path('docs/clusters.js').read_text().split('=',1)[1].strip(';\n'))
        areas=json.loads(Path('docs/community.js').read_text().split('=',1)[1].strip(';\n'))['tracts']
        self.assertEqual(len(data['byId']),193)
        self.assertEqual(len(features),193)
        for f in features:
            row=f['properties']
            d=data['byId'][row['geoid']]
            self.assertEqual(row['cluster'],d['cluster'])
            self.assertEqual(row['cluster']=='neutral',row['q']>.05)
        for a in areas:
            d=data['byId'][a['geoid']]
            if d['cluster']=='hot':
                self.assertTrue(any(Polygon(r).contains(Point(d['focus'])) for r in a['rings']))
        self.assertEqual(data['meta']['queen']['hot'],1)
        self.assertEqual(data['meta']['rook']['hot'],1)

    def test_reference_formula(self):
        features=json.loads((ROOT/'clusters.geojson').read_text())['features']
        w,_=weights([shape(f['geometry']) for f in features])
        v=np.array([f['properties']['heat'] for f in features])
        z=v-v.mean()
        expected=len(v)*sum(z[i]*z[j] for i,j in zip(*np.where(w)))/(w.sum()*sum(z*z))
        summary=json.loads((ROOT/'summary.json').read_text())
        self.assertAlmostEqual(expected,summary['queen']['moran'],places=6)
        for i,f in enumerate(features):
            idx=np.flatnonzero(w[i])
            total=v[idx].sum()+v[i]
            k=len(idx)+1
            value=(total-k*v.mean())/(v.std()*np.sqrt(k*(len(v)-k)/(len(v)-1)))
            self.assertAlmostEqual(value,f['properties']['gi_z'],places=4)
