import unittest, sqlite3
from analytics import study
from assurance import reason, weight
from pipeline import save
from contextlib import closing


class Release(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.d=study()
        with closing(sqlite3.connect(':memory:')) as db:
            save(db,cls.d)

    def test_missing_reasons(self):
        self.assertEqual([reason(x) for x in ['*','','Not Available','Not Applicable','NaN','0']],
                         ['Suppressed','Missing','Unavailable','Not applicable','Invalid','Available'])

    def test_unrated(self):
        r=weight([dict(stars=None,discharges=10,medicare=100)])
        self.assertEqual(r['volume_pct'],0)
        self.assertIsNone(r['rated_per_discharge'])

    def test_bridge(self):
        r=next(x for x in self.d['bridge'] if x['area']=='CT' and x['year']==2024)
        self.assertEqual((r['selected_sum'],r['unallocated']),(438.52,14.57))

    def test_population(self):
        s=[x for x in self.d['sensitivity'] if x['state']=='CT']
        self.assertGreater(s[0]['population_pct'],s[-1]['population_pct'])

    def test_rating_baseline(self):
        r=self.d['exposure'][0]
        self.assertEqual([r[k] for k in ('rated','rated_discharges','rated_usd')],[2644,6813972,105706440902])

    def test_leading_zero(self):
        self.assertTrue(any(x['ccn']=='070002' for x in self.d['hospitals']))

    def test_fault_on_copy(self):
        d=study()
        d['hospitals'][0]['discharges']+=1
        with self.assertRaisesRegex(ValueError,'Discharges to source'):
            with closing(sqlite3.connect(':memory:')) as db:
                save(db,d)
