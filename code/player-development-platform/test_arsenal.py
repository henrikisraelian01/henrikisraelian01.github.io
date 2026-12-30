"""Tests for the 3.3.1 pitch arsenal lab: data, published-figure checks, models, profile audit and built files.

Run with:  python -m unittest test_arsenal
Needs numpy and pandas (the same as build_arsenal.py). Nothing here touches the network.
"""
import json
import re
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

import build_arsenal as B

ROOT = Path(__file__).resolve().parent
DATA = ROOT / 'data' / 'arsenal'


def page_payload(path):
    html = path.read_text(encoding='utf-8')
    m = re.search(r'<script id="lab" type="application/json">(.*?)</script>', html, re.S)
    return json.loads(m.group(1))


class Arsenal(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.league = json.loads((DATA / 'league.json').read_text())
        cls.checks = json.loads((DATA / 'checks.json').read_text())
        cls.page = page_payload(ROOT / 'public' / 'arsenal-lab.html')
        # A fresh page build from the stored data. It must match the page that ships.
        cls.fresh = B.page_stage()

    # ---------------------------------------------------------------- source
    def test_snapshot_is_pinned(self):
        snap = self.league['snapshot']
        self.assertEqual(snap['repo'], B.REPO)
        self.assertEqual(snap['commit'], B.COMMIT)
        self.assertEqual({f['file']: f['sha256'] for f in snap['files']}, B.SNAPSHOT)
        # Classified regular-season pitches (the raw files hold 709,227, 709,909 and 714,114 rows).
        self.assertEqual(self.league['league_pitches'], {'2024': 709171, '2025': 709838, '2026': 714060})

    def test_shipped_page_matches_a_fresh_build(self):
        self.assertEqual(json.dumps(self.page, sort_keys=True), json.dumps(self.fresh, sort_keys=True))

    # ---------------------------------------------------------------- checks
    def test_every_published_figure_matches(self):
        refs = self.checks['reference']
        self.assertEqual(len(refs), 75)
        kinds = {r['source'] for r in refs}
        self.assertTrue({'savant_scott_2026', 'savant_slaten_2026', 'mlb_scott_outlook', 'mlb_scott_mix', 'metsmerized_scott_may'} <= kinds)
        failed = [r['item'] for r in refs if not r['passed']]
        self.assertEqual(failed, [])
        for r in refs:
            self.assertTrue(r['url'].startswith('https://'), r['item'])

    def test_every_pitcher_season_passes_integrity(self):
        rows = self.checks['integrity']
        self.assertEqual(len(rows), 21)
        for r in rows:
            self.assertTrue(r['passed'], r)
            self.assertEqual(r['release_out_of_range'], 0, r)
            self.assertEqual(r['duplicates'], 0)
            self.assertTrue(r['one_event_per_pa'])

    def test_scott_2026_against_mlb_com(self):
        t = self.page['seasons']['scott-2026']['totals']
        self.assertEqual((t['pitches'], t['pa'], t['k'], t['bb']), (1964, 474, 134, 47))
        self.assertEqual((t['whiffs'], t['swings']), (262, 972))
        self.assertAlmostEqual(100 * t['whiffs'] / t['swings'], 27.0, delta=0.05)
        self.assertAlmostEqual(100 * t['k'] / t['pa'], 28.3, delta=0.05)
        self.assertEqual((t['games'], t['starts']), (23, 23))

    def test_seasons_covered(self):
        keys = sorted(self.page['seasons'])
        self.assertEqual(len(keys), 21)
        self.assertIn('detmers-2026', keys)
        self.assertIn('morgan-2021', keys)
        self.assertNotIn('scott-2025', keys)  # he did not pitch in the majors in 2025
        self.assertFalse(self.page['seasons']['morgan-2022']['league_ok'])
        self.assertTrue(self.page['seasons']['scott-2026']['league_ok'])

    # ---------------------------------------------------------------- Savant export
    def test_savant_exports_match_manifest(self):
        man = json.loads((DATA / 'savant' / 'MANIFEST.json').read_text())
        self.assertEqual({m['rows'] for m in man.values()}, {22107, 2431})
        for m in man.values():
            self.assertEqual(B.sha256(DATA / 'savant' / m['file']), m['stored_sha256'])

    def test_savant_export_agrees_with_public_copy(self):
        v = self.checks['savant']
        self.assertEqual((v['matched'], v['only_pinned']), (22052, 0))
        self.assertEqual(v['only_savant'], 55)
        self.assertTrue(set(v['only_savant_by_description']) <= {'automatic_ball', 'automatic_strike'})
        for f in ('release_speed', 'release_spin_rate', 'pfx_x', 'pfx_z', 'plate_x', 'plate_z', 'launch_speed'):
            self.assertLess(v['fields'][f]['max_abs_diff'], 1e-6, f)
        self.assertLessEqual(v['fields']['pitch_type']['differ'], 1)
        self.assertLessEqual(v['fields']['zone']['differ'], 3)
        self.assertEqual(v['starts_differ'], 0)

    def test_games_and_starts_match_lahman(self):
        rows = self.checks['study_games']
        self.assertEqual(len(rows), 12)
        self.assertTrue(all(r['passed'] for r in rows), [r for r in rows if not r['passed']])

    def test_morgan_totals_match_lahman(self):
        a, b = self.page['seasons']['morgan-2021']['totals'], self.page['seasons']['morgan-2022']['totals']
        self.assertEqual((a['pa'], a['k'], a['bb'], a['hbp'], a['hr']), (379, 81, 22, 4, 20))
        self.assertEqual((b['pa'], b['k'], b['bb'], b['hbp'], b['hr']), (256, 72, 13, 2, 10))

    def test_teams_come_from_the_data(self):
        teams = {p['key']: p['teams'] for p in self.page['pitchers']}
        self.assertEqual(teams['scott'], {'2024': 'NYM', '2026': 'NYM'})
        self.assertEqual(teams['morgan'], {'2021': 'CLE', '2022': 'CLE'})
        self.assertEqual(teams['detmers']['2026'], 'LAA')

    # ---------------------------------------------------------------- release
    def test_release_measures_are_plausible(self):
        for k, s in self.page['seasons'].items():
            r = s['release']
            self.assertTrue(5.0 < r['all']['ext'] < 7.6, k)
            self.assertTrue(4.0 < r['all']['height'] < 7.5, k)
            self.assertTrue(0 < r['all']['arm'] < 90, k)
            for t, x in r['types'].items():
                self.assertTrue(-12 < x['vaa'] < 0, (k, t))
                if t in ('FF', 'SI') and x['n'] >= 50:
                    self.assertTrue(120 <= x['sax'] <= 240, (k, t))   # backspin side of the clock, either hand

    def test_total_drop_matches_savant_pages(self):
        # Savant's pitch pages give 2026 drop with gravity in whole inches.
        pub = {'scott': {'FF': 14, 'ST': 36, 'FC': 26, 'CU': 48, 'FS': 37, 'SI': 23},
               'slaten': {'FC': 22, 'FF': 12, 'ST': 35, 'SI': 14, 'CU': 52}}
        for who, d in pub.items():
            rel = self.page['seasons'][f'{who}-2026']['release']['types']
            for t, inches in d.items():
                self.assertLessEqual(abs(rel[t]['drop'] - inches), 1.0, (who, t, rel[t]['drop']))

    def test_vertical_approach_angle_formula(self):
        # A pitch thrown flat from 50 ft with no vertical velocity or acceleration enters at 0 degrees.
        import pandas as pd
        f = pd.DataFrame(dict(p_throws=['R'], release_pos_x=[-2.0], release_pos_z=[6.0], release_extension=[6.5], arm_angle=[40.0],
                              spin_axis=[180.0], pfx_x=[0.0], pfx_z=[1.0], api_break_z_with_gravity=[1.2], vy0=[-130.0], ay=[25.0], vz0=[0.0], az=[0.0]))
        r = B.derive_release(f)
        self.assertAlmostEqual(float(r.vaa.iloc[0]), 0.0, places=9)
        self.assertAlmostEqual(float(r.oax.iloc[0]), 180.0, places=9)   # straight up is pure backspin
        self.assertAlmostEqual(float(r.dev.iloc[0]), 0.0, places=9)
        self.assertAlmostEqual(float(r.rel_side.iloc[0]), 2.0, places=9)  # arm side is positive for a right-hander

    # ---------------------------------------------------------------- arithmetic
    def test_usage_sums_to_100_and_counts_add_up(self):
        for k, s in self.page['seasons'].items():
            n = sum(r['n'] for r in s['arsenal'])
            self.assertEqual(n, s['totals']['pitches'], k)
            self.assertEqual(n, len(s['pitches']['t']), k)
            self.assertAlmostEqual(sum(r['usage'] for r in s['arsenal']), 100, delta=0.6, msg=k)

    def test_summary_csv_agrees_with_page(self):
        csv = pd.read_csv(DATA / 'arsenal_summary.csv')
        for k, s in self.page['seasons'].items():
            p = next(x for x in self.page['pitchers'] if x['key'] == s['pitcher'])
            sub = csv[(csv.mlbam_id == p['id']) & (csv.season == s['season'])].set_index('pitch_type')
            for r in s['arsenal']:
                self.assertEqual(int(sub.loc[r['pitch_type'], 'n']), r['n'], (k, r['pitch_type']))
                self.assertAlmostEqual(float(sub.loc[r['pitch_type'], 'velo']), r['velo'], places=1)

    def test_wilson_interval(self):
        lo, hi = B.wilson(262, 972)
        self.assertLess(lo, 27.0)
        self.assertGreater(hi, 27.0)
        self.assertEqual(B.wilson(0, 0), [None, None])

    # ---------------------------------------------------------------- model
    def test_model_was_tested_out_of_sample(self):
        m = self.league['model']
        self.assertEqual(m['train_seasons'], [2024, 2025])
        self.assertEqual(m['test_season'], 2026)
        self.assertIn('before', B.prior_fastballs.__doc__)

    def test_fastball_features_use_only_earlier_games(self):
        import pandas as pd
        raw = B.load_savant()
        d = B.derive(raw)
        prior = B.prior_fastballs(d)
        x = prior[(prior.pitcher == 681035) & (prior.season == 2026)].sort_values(['game_date', 'game_pk']).reset_index(drop=True)
        g = d[(d.pitcher == 681035) & (d.season == 2026) & (d.pitch_type == 'FF')]
        # Scott's first 2026 game falls back to 2024; the third game uses only the first two.
        self.assertEqual(x.fb_source.iloc[0], 'previous season')
        self.assertAlmostEqual(x.fb_velo.iloc[0], d[(d.pitcher == 681035) & (d.season == 2024) & (d.pitch_type == 'FF')].velo.mean(), places=9)
        first_two = sorted(g.game_date.unique())[:2]
        self.assertEqual(x.fb_source.iloc[2], 'season to date')
        self.assertAlmostEqual(x.fb_velo.iloc[2], g[g.game_date.isin(first_two)].velo.mean(), places=9)

    def test_model_holdouts_and_location(self):
        ev = self.league['model']['eval']
        for g in ('FB', 'BR', 'OS'):
            self.assertGreaterEqual(ev[g]['pitcher_holdout']['gain_lo'], 0, g)
        self.assertLess(ev['CB']['pitcher_holdout']['gain_lo'], 0)   # the page warns about curveballs
        for g in ev:
            self.assertGreater(ev[g]['location']['gain_lo'], 0, g)
            self.assertGreater(ev[g]['location']['auc_location'], ev[g]['auc_model'], g)
            self.assertLess(ev[g]['ece'], 0.03, g)
        pl, yy = self.league['model']['pitcher_level'], self.league['model']['year_to_year']
        self.assertLess(pl['mae_loc'], pl['mae_shape'])
        self.assertLess(pl['mae_shape'], pl['mae_avg'])
        self.assertLess(yy['mae_actual'], yy['mae_shape'])   # the page says last season's rate predicts better

    def test_model_beats_the_baseline_where_claimed(self):
        ev = self.league['model']['eval']
        for g in ('FB', 'BR', 'OS'):
            self.assertGreater(ev[g]['gain_lo'], 0, g)
            self.assertLess(ev[g]['logloss_model'], ev[g]['logloss_type_avg'], g)
        # Curveballs: the page says the gain is within noise.
        self.assertLessEqual(ev['CB']['gain_lo'], 0)
        for g in ev:
            self.assertLess(abs(ev[g]['logloss_gbm'] - ev[g]['logloss_model']), 0.0025, g)

    def test_prediction_is_reproducible_and_matches_the_page(self):
        s = self.page['seasons']['scott-2026']
        pw = np.array([np.nan if v is None else v / 1000 for v in s['pitches']['pw']])
        mdl = s['model']['FF']
        # The page's expected rate is the mean of the per-swing probabilities it ships.
        ff = np.array([B.ORDER[t] == 'FF' for t in s['pitches']['t']])
        sw = np.array([c in 'STFX' for c in s['pitches']['code']])
        self.assertAlmostEqual(100 * np.nanmean(pw[ff & sw]), mdl['expected'], delta=0.1)
        self.assertEqual(mdl['swings'], int((ff & sw & ~np.isnan(pw)).sum()))

    def test_probabilities_are_valid(self):
        for k, s in self.page['seasons'].items():
            vals = [v for v in s['pitches']['pw'] if v is not None]
            self.assertTrue(vals, k)
            self.assertTrue(all(0 <= v <= 1000 for v in vals), k)

    # ---------------------------------------------------------------- platform
    def test_profile_audit_is_current_and_closed(self):
        import profile_audit as PA
        fresh = PA.audit(apply=False)
        stored = json.loads((DATA / 'profile_audit.json').read_text())
        self.assertEqual(json.dumps(fresh, sort_keys=True), json.dumps(stored, sort_keys=True))
        ts = (ROOT / 'src' / 'profileAudit.ts').read_text()
        self.assertIn(json.dumps(stored['players']['scott']['rows'][0]['basis']), ts)
        for who, p in stored['players'].items():
            self.assertEqual(p['open'], 0, who)
            self.assertTrue(p['corrected'] >= p['outside'], who)
        # The frozen 3.2 values are what the audit compares against.
        frozen = json.loads((DATA / 'profile_values_3_2.json').read_text())
        self.assertEqual(frozen['scott']['arsenal']['Sweeper']['velo'], 84.1)
        self.assertEqual(frozen['slaten']['arsenal']['4-Seam Fastball']['hb'], 7.8)

    def test_dist_copies_are_current(self):
        lab = (ROOT / 'public' / 'arsenal-lab.html').read_bytes()
        self.assertEqual((ROOT / 'dist' / 'arsenal-lab.html').read_bytes(), lab)
        portable = (ROOT / 'dist' / 'player-development-3.5.html').read_text(encoding='utf-8')
        m = re.search(r'<script type="application/json" id="pdp-arsenal">(.*?)</script>', portable, re.S)
        self.assertIsNotNone(m)
        self.assertEqual(json.loads(m.group(1)).encode('utf-8'), lab)
        m = re.search(r'<script type="application/json" id="pdp-study">(.*?)</script>', portable, re.S)
        self.assertEqual(json.loads(m.group(1)).encode('utf-8'), (ROOT / 'public' / 'bullpen-study.html').read_bytes())


if __name__ == '__main__':
    unittest.main()
