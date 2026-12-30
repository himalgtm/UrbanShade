import csv
import unittest
from findings import calculate, RESULT, DOCS


class FindingsTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.meta, cls.heat, cls.zones, cls.rows = calculate()

    def test_coverage(self):
        outside = self.zones == 0
        self.assertEqual(((self.heat <= 4) & outside).sum(), 169)
        self.assertEqual(((self.heat == 4) & outside).sum(), 1)
        self.assertEqual(sum(r['recurring'] for r in self.rows)+1, 21472)
        self.assertEqual(sum(r['mapped'] for r in self.rows)+169, 2528710)

    def test_comparison(self):
        six = [r for r in self.rows if r['stable']]
        self.assertEqual(len(six), 6)
        self.assertEqual(sum(r['mapped'] for r in six), 7672)
        self.assertEqual({r['tract']:r['recurring'] for r in six if r['recurring']},
                         {'216.41':17,'216.13':3})
        self.assertEqual(min(six,key=lambda r:r['balanced'])['tract'], '216.35')

    def test_exports(self):
        with (RESULT/'priority/recurrence.csv').open() as source:
            rows = list(csv.DictReader(source))
        self.assertEqual(len(rows),193)
        for a,b in zip(rows,sorted(self.rows,key=lambda r:r['balanced'])):
            self.assertEqual(a,{k:str(v) for k,v in b.items()})
        self.assertTrue((DOCS/'urban-shade.pdf').read_bytes().startswith(b'%PDF'))
        self.assertTrue((DOCS/'urban-shade.png').read_bytes().startswith(b'\x89PNG'))
