import csv
import json
from pathlib import Path
import unittest

import numpy as np
from rasterio.warp import transform_geom
from shapely.geometry import shape
from spatial import weights
from model import OUT, FEATURES, splits


class Validation(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        payload=json.loads(Path('docs/model-data.js').read_text().split('=',1)[1].strip(';\n'))
        cls.predictions=payload['byId']
        cls.stats=payload['stats']
        items=json.loads(Path('results/community/tracts.geojson').read_text())['features']
        cls.features=sorted(items,key=lambda f:f['properties']['geoid'])
        cls.ids=[f['properties']['geoid'] for f in cls.features]

    def test_no_touching_train_tracts(self):
        polys=[shape(transform_geom(4326,32614,f['geometry'])) for f in self.features]
        adj,_=weights(polys)
        for axis,name in enumerate(['west_east','south_north']):
            rows=self.predictions[name]
            seen=[]
            for i,(train,test) in enumerate(splits(polys,adj,axis),1):
                seen.extend(test)
                self.assertFalse(set(train)&set(test))
                self.assertFalse(adj[np.ix_(train,test)].any())
                baseline=np.mean([self.features[t]['properties']['heat'] for t in train])
                for j in test:
                    self.assertEqual(rows[self.ids[j]]['fold'],i)
                    self.assertAlmostEqual(rows[self.ids[j]]['mean'],baseline,places=5)
            self.assertEqual(sorted(seen),list(range(193)))

    def test_correct_metrics(self):
        self.assertEqual(json.loads((OUT/'metrics.json').read_text()),self.stats)
        for name,rows in self.predictions.items():
            y=np.array([v['observed'] for v in rows.values()])
            for key,stats in self.stats[name]['metrics'].items():
                diff=y-np.array([v[key] for v in rows.values()])
                self.assertAlmostEqual(stats['mae'],np.abs(diff).mean(),delta=.00001)
                self.assertAlmostEqual(stats['rmse'],np.sqrt(np.mean(diff**2)),delta=.00001)
                self.assertAlmostEqual(stats['r2'],1-np.mean(diff**2)/np.var(y),delta=.00001)

    def test_inputs_and_exports(self):
        for name,rows in self.predictions.items():
            with (OUT/(name+'.csv')).open() as f:
                data=list(csv.DictReader(f))
            self.assertEqual([r['geoid'] for r in data],self.ids)
            for r,feature in zip(data,self.features):
                d=rows[r['geoid']]
                self.assertEqual(d['observed'],feature['properties']['heat'])
                self.assertTrue(0<=d['impervious']<=100 and -1<=d['ndvi']<=1)
                for key in FEATURES+['mean','linear','forest','xgb']:
                    self.assertEqual(float(r[key]),d[key])

    def test_shap_additivity(self):
        for rows in self.predictions.values():
            for r in rows.values():
                value=r['shap_base']+sum(r['shap_'+k] for k in FEATURES)
                self.assertAlmostEqual(r['xgb'],value,delta=.0001)
