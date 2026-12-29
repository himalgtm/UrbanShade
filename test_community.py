import csv
import json
import unittest
from statistics import median
from pathlib import Path
from community import proportion, DEST

class Community(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data=json.loads(Path('docs/community.js').read_text().split('=',1)[1].rstrip(';\n'))
        cls.rows=cls.data['tracts']

    def test_join(self):
        ids={r['geoid'] for r in self.rows}
        self.assertEqual(len(ids),193)
        self.assertTrue(all(k.startswith('48121') for k in ids))
        with (DEST/'tracts.csv').open() as f:
            self.assertEqual(ids,{r['geoid'] for r in csv.DictReader(f)})
        self.assertEqual(ids,{f['properties']['geoid'] for f in json.loads((DEST/'tracts.geojson').read_text())['features']})
        self.assertEqual(sum(r['population'] for r in self.rows),979561)

    def test_comparisons(self):
        for key in ['poverty','income','density','older']:
            group=sorted(self.rows,key=lambda r:r[key])
            for part,name in [(group[:48],'low'),(group[-48:],'high')]:
                for var in ['heat','canopy']:
                    self.assertEqual(round(median(r[var] for r in part),2),self.data['stats'][key][name][var])

    def test_coverage(self):
        for r in self.rows:
            self.assertTrue(0<r['coverage']<=100 and r['cells']>0)
            self.assertTrue(0<=r['poverty']<=100 and 0<=r['older']<=100)
            self.assertTrue(r['rings'])
            self.assertAlmostEqual(r['heat'],median(r['summer_'+str(y)] for y in range(2022,2026)),delta=.011)

    def test_margin(self):
        self.assertEqual(proportion([100,0,20,3,10,4],[2,3]),(30,5))
        self.assertEqual(proportion([0,0,0,0],[2]),(None,None))
