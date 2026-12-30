"""Checks for study construction, metric derivation, and temporal separation."""
import csv, math, unittest
from collections import Counter
from copy import deepcopy
import build_study as b

class TestStudy(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw, cls.league = b.examples()
        cls.d = b.client()
        cls.train = [t for t in cls.raw if t['year']<b.TEST and t['group']=='scored']
        cls.test = [t for t in cls.raw if t['year']>=b.TEST and t['group']=='scored']

    def test_exhaustive_flow(self):
        self.assertEqual(len(self.raw),6893)
        self.assertEqual(Counter(t['group'] for t in self.raw),{'absent':513,'other':6069,'short':79,'scored':232})
        self.assertEqual(len({(t['id'],t['year']) for t in self.raw}),len(self.raw))

    def test_before_role(self):
        for t in self.raw:
            a=t['a'];self.assertGreaterEqual(a['IPouts'],150)
            self.assertGreaterEqual(a['GS'],10);self.assertGreaterEqual(a['GS']/a['G'],0.8)

    def test_after_role(self):
        for t in self.d['rows']:
            s=t['b']
            self.assertGreaterEqual((s['G']-s['GS'])/s['G'],.8)
            self.assertGreaterEqual(s['IPouts'],60)

    def test_borderlines(self):
        for g,gs,outs,want in [(0,0,0,'absent'),(5,1,60,'scored'),(5,1,59,'short'),(4,1,90,'other')]:
            self.assertEqual(b.category(dict(bG=g,bGS=gs,bIPouts=outs)),want)

    def test_fip_reconstruct(self):
        for r in b.rows(b.DATA/'league.csv'):
            y=int(r['year']);ip=int(r['IPouts'])/3
            base=13*int(r['HR'])+3*(int(r['BB'])+int(r['HBP']))-2*int(r['SO'])
            self.assertAlmostEqual(base/ip+self.league[y]['c'],int(r['ER'])*9/ip,12)

    def test_traded_player(self):
        row=next(t for t in self.raw if t['id']=='weavelu01' and t['year']==2024)
        self.assertEqual(row['fromTeam'],'CIN/SEA/NYA')
        self.assertEqual((row['a']['G'],row['a']['GS'],row['a']['IPouts']),(29,25,371))

    def test_direction_and_cutoff(self):
        self.assertEqual(self.d['checks']['main']['lower'],137)
        self.assertEqual(self.d['checks']['main']['higher'],95)
        self.assertEqual(self.d['checks']['any']['n'],311)
        self.assertLess(self.d['checks']['main']['mean'],0)
        self.assertGreater(self.d['checks']['any']['mean'],0)
        self.assertLess(self.d['checks']['any']['median'],0)
        self.assertEqual(self.d['checks']['pure']['n'],29)

    def test_separation(self):
        self.assertEqual((len(self.train),len(self.test)),(171,61))
        self.assertTrue({t['id'] for t in self.train}.isdisjoint(t['id'] for t in self.test))
        self.assertEqual(max(t['year'] for t in self.train),2014)
        self.assertEqual(min(t['year'] for t in self.test),2015)
        for t in self.d['rows']+self.d['small']:
            self.assertEqual('pred' in t,t['year']>=2015 and t['b']['IPouts']>=60)

    def test_forecast_inputs(self):
        model=b.fit(self.train)
        for t in self.test:
            future=deepcopy(t);future['b']={'fip':999}
            a={col:t['a'][col] for col in ['BFP','HR','SO','BB','HBP','fip','lg']}
            self.assertEqual(b.predict(a,model),b.predict(future['a'],model))
        with self.assertRaises(AssertionError):b.fit(self.train+self.test)

    def test_error_table(self):
        for k,value in [('carry',1.24754),('average',.97660),('shift',1.19070),('ridge',.94493)]:
            errors=[t['pred'][k]-t['b']['fip'] for t in self.d['rows'] if 'pred' in t]
            self.assertAlmostEqual(math.sqrt(sum(e*e for e in errors)/len(errors)),value,5)
        lower,upper=self.d['boot95']
        self.assertLess(lower,0);self.assertGreater(upper,0)

    def test_crosswalk(self):
        ids=list(b.rows(b.DATA/'legacy_crosswalk.csv'))
        self.assertEqual(len(set(r['lahmanID'] for r in ids)),60)
        self.assertEqual(sum(bool(r['qualifyingOutcomeYear']) for r in ids),5)

    def test_season_sample(self):
        t=next(t for t in self.d['rows'] if t['id']=='morgael01' and t['year']==2022)
        self.assertAlmostEqual(t['a']['fip'],5.14,2)
        self.assertAlmostEqual(t['b']['fip'],3.58,2)
        self.assertAlmostEqual(t['pred']['ridge'],4.09,2)

if __name__=='__main__':unittest.main()
