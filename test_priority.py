import csv
import json
import unittest
from pathlib import Path

import numpy as np
import rasterio

from priority import KEYS, OUT, WEIGHTS, percentile, score, screen


class PriorityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        js = Path('docs/priority-data.js').read_text()
        cls.data = json.loads(js.split('=', 1)[1].strip(';\n'))['byId']

    def test_screen(self):
        cover = np.array([[21, 22, 21, 22, 11, 21, 21, 21, 21]])
        paved = np.array([[29, 0, 0, 0, 0, 30, 0, 0, 0]])
        trees = np.array([[9, 0, 0, 0, 0, 0, 10, 255, 0]])
        np.testing.assert_array_equal(screen(cover, paved, trees),
                                      [[1, 1, 1, 1, 0, 0, 0, 255, 0]])
        diagonal = np.eye(4, dtype=int)*10 + 11
        self.assertFalse(screen(diagonal, diagonal, diagonal*0).any())

    def test_ties(self):
        np.testing.assert_allclose(percentile([1, 2, 2, 3]), [0, .5, .5, 1])

    def test_scenarios(self):
        rows = score([dict(r) for r in self.data.values()])
        self.assertEqual(len(rows), 193)
        self.assertEqual(sum(r['top10_count'] == 3 for r in rows), 6)
        for name, weights in WEIGHTS.items():
            self.assertEqual(sum(weights), 100)
            self.assertEqual(sorted(r[name+'_rank'] for r in rows), list(range(1, 194)))
            for r in rows:
                total = sum(r[k+'_pctile']*w/100 for k,w in zip(KEYS, weights))
                self.assertAlmostEqual(total, r[name+'_score'], delta=.0002)
                self.assertEqual(r, self.data[r['geoid']])

    def test_exports(self):
        with (OUT/'rankings.csv').open() as source:
            rows = list(csv.DictReader(source))
        self.assertEqual({r['geoid'] for r in rows}, set(self.data))
        features = json.loads((OUT/'tracts.geojson').read_text())['features']
        self.assertEqual({f['properties']['geoid'] for f in features}, set(self.data))
        for f in features:
            props = f['properties']
            self.assertTrue(self.data[props['geoid']].items() <= props.items())
        with rasterio.open(OUT/'screen.tif') as src:
            mask = src.read(1)
            self.assertEqual(src.res, (30, 30))
            self.assertEqual(np.sum(mask == 1), sum(int(r['review_cells']) for r in rows))
            self.assertEqual(np.sum(mask != 255), sum(int(r['mapped_cells']) for r in rows))
        for r in rows:
            self.assertAlmostEqual(float(r['review_ha']), int(r['review_cells'])*.09)
            self.assertEqual(self.data[r['geoid']]['balanced_rank'], int(r['balanced_rank']))
