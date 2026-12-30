"""Tests for the 3.4 prospect lab build (build_prospects.py).

Run with:  python -m unittest test_prospects -v
Needs the outputs of `python build_prospects.py` in data/prospects and public/prospect-lab.html.
The tests read those outputs and go back to the source files where a number can be checked directly.
"""
import gzip
import hashlib
import json
import math
import re
import unittest
from collections import Counter
from pathlib import Path

import numpy as np
import pandas as pd

import build_prospects as B

ROOT = Path(__file__).resolve().parent
OUT = ROOT / 'data' / 'prospects'
P = json.loads((OUT / 'payload.json').read_text())
PL = P['players']
EVAL = json.loads((OUT / 'model_evaluation.json').read_text())
OUTS = ('next', 'mlb2', 'sustain')
FULL_SEASON = ('Single-A', 'High-A', 'Double-A', 'Triple-A')
FLAG_CODES = {'contact', 'discipline', 'power', 'power_drop', 'babip', 'speed', 'promote', 'command', 'bats', 'hr', 'luck', 'innings', 'old', 'young', 'small'}


def design_from_record(r, model):
    """The model inputs rebuilt from what the page stores, the same way src/prospects.js does it."""
    k, X = r['k'], {}
    for i in range(6):
        X[f'lvl_{i}'] = float(r['lv'] == i)
    ar = 0 if r['ar'] is None else r['ar'] / 100
    ar = min(8, max(-6, ar))
    X['age_rel'], X['age_rel2'] = ar, ar * ar
    X['log_n_top'], X['log_n_all'] = math.log1p(r['nt']), math.log1p(r['na'])
    perf = B.PERF_H if k == 'h' else B.PERF_P
    for i, c in enumerate(perf):
        v = 100 if r['sx'][i] is None else r['sx'][i] / 10
        X[c] = (min(300, max(20, v)) - 100) / 100
    n = len(perf)
    if k == 'h':
        for g in ('C', 'MI', 'CI', 'OF', 'DH'):
            X['pos_' + g] = float(r['pos'] == g)
        key = 'ops_top'
    else:
        X['gs_share'] = (r.get('gs') or 0) / 1000
        X['log_ip'] = math.log1p((r.get('ip') or 0) / 3)
        X['kbb_top'] = X['k_top'] - X['bb_top']
        key = 'kbb_top'
    X['pro_years'] = min(12, max(0, r['sx'][n]))
    X['up_in_season'] = (r['f'] >> 3) & 1
    X['step'] = min(3, max(-2, r['sx'][n + 1]))
    X['new'] = r['sx'][n + 2]
    for i in range(6):
        X[f'age_x_{i}'] = X[f'lvl_{i}'] * ar
        X[f'perf_x_{i}'] = X[f'lvl_{i}'] * X[key]
    return np.array([X[f] for f in model['features']])


class SourceData(unittest.TestCase):
    def test_files_match_manifest(self):
        man = json.loads((B.MILB / 'MANIFEST.json').read_text())
        for name, m in man['files'].items():
            raw = gzip.decompress((B.MILB / (name + '.gz')).read_bytes())
            self.assertEqual(hashlib.sha256(raw).hexdigest(), m['sha256'], name)
            self.assertEqual(P['meta']['built_from']['files'][name]['sha256'], m['sha256'])

    def test_cleaning_log_adds_up(self):
        for c in P['meta']['clean']:
            dropped = c['unidentified'] + c['mexican_league'] + c['no_plate_appearances'] + c['pitchers_batting'] + c['position_players_pitching']
            self.assertEqual(c['rows'], dropped + c['kept'], c['file'])

    def test_no_mexican_league_or_mop_up_pitching_left(self):
        res, _ = B.clean(B.load())
        self.assertFalse((res['MiLB_hitting'].reported_league_id == B.MEX).any())
        p = res['MiLB_pitching']
        self.assertFalse((~p.position.isin(['P', 'TWP']) & (p.battersFaced < 50)).any())
        self.assertFalse((res['MiLB_hitting'].position == 'P').any())


class Organizations(unittest.TestCase):
    def test_one_affiliate_per_club_at_each_full_season_level(self):
        teams = pd.DataFrame(P['meta']['teams'])
        for lv in FULL_SEASON:
            t = teams[teams.level == lv]
            self.assertEqual(len(t), 30, lv)
            self.assertEqual(t.org.nunique(), 30, lv)
        self.assertTrue(P['meta']['org_check']['one_per_level'])

    def test_clubs_come_from_mlb_com(self):
        oc = P['meta']['org_check']
        full = [t for t in P['meta']['teams'] if t['level'] in FULL_SEASON]
        self.assertEqual(len(full), 120)
        self.assertTrue(all(t['method'].startswith('MLB.com list') for t in full))
        self.assertEqual(sum(t['method'] != 'MLB.com list' for t in full), 3)
        self.assertEqual(len(oc['renames']), 3)
        self.assertTrue(all(r['source_url'].startswith('https://www.m') for r in oc['renames']))
        self.assertTrue(all(t['parent_mlb_id'] == B.PARENT_MLB_ID[t['org']] for t in P['meta']['teams']))
        self.assertEqual(len(set(B.PARENT_MLB_ID.values())), 30)
        self.assertEqual(oc['agree'], oc['verified'])

    def test_players_take_the_verified_club(self):
        club = {t['team']: t['org'] for t in P['meta']['teams']}
        for r in PL:
            self.assertEqual(r['o'], club[P['team_names'][r['t']]], r['n'])

    def test_club_history_flags(self):
        cross = [r for r in PL if r['f'] & 64]
        self.assertTrue(cross)
        for r in cross:
            self.assertGreater(len(r['oc']), 1)
            self.assertIn(r['o'], r['oc'])
        multi = sum(1 for r in PL if r['f'] & 4)
        self.assertGreater(multi, 600)

    def test_two_way_players_share_one_club(self):
        by = {}
        for r in PL:
            by.setdefault(r['id'], []).append(r)
        two = [v for v in by.values() if len(v) > 1]
        self.assertTrue(two)
        self.assertTrue(all(sorted(x['k'] for x in v) == ['h', 'p'] for v in two))
        self.assertTrue(all(len({x['o'] for x in v}) == 1 for v in two))

    def test_build_records_its_versions(self):
        v = P['meta']['versions']
        req = (ROOT / 'requirements.txt').read_text()
        for name, key in (('numpy', 'numpy'), ('pandas', 'pandas'), ('scipy', 'scipy'), ('scikit-learn', 'scikit_learn')):
            self.assertIn(f'{name}=={v[key]}', req)

    def test_held_out_team_names_match(self):
        checks = P['meta']['org_check']['name_check']
        self.assertGreaterEqual(len(checks), 10)
        self.assertTrue(all(c['passed'] for c in checks), [c for c in checks if not c['passed']])

    def test_every_player_has_a_club_and_known_mets_affiliates(self):
        self.assertTrue(all(r['o'] in P['meta']['orgs'] for r in PL))
        mets = {t['team'] for t in P['meta']['teams'] if t['org'] == 'NYM'}
        self.assertTrue({'Syracuse Mets', 'Binghamton Rumble Ponies', 'St. Lucie Mets'} <= mets, mets)


class Model(unittest.TestCase):
    def test_chronological_design(self):
        self.assertEqual(P['meta']['train_end'], 2016)
        self.assertEqual(P['meta']['valid'], [2017, 2018])
        for k in 'hp':
            for o in OUTS:
                seasons = [int(y) for y in EVAL[k][o]['test']['by_season']]
                self.assertTrue(min(seasons) >= 2021 and 2019 not in seasons and 2020 not in seasons, (k, o, seasons))

    def test_beats_level_and_age_on_unseen_seasons(self):
        for k in 'hp':
            for o in OUTS:
                t = EVAL[k][o]['test']
                self.assertLess(t['logloss']['model'], t['logloss']['level_age'], (k, o))
                self.assertGreater(t['auc']['model'], t['auc']['level_age'] + 0.03, (k, o))
                self.assertGreater(t['gain_lo'], 0, (k, o))

    def test_calibrated_on_average(self):
        for k in 'hp':
            for o in OUTS:
                c = np.array(EVAL[k][o]['test']['calibration'])
                pred, act = (c[:, 0] * c[:, 2]).sum() / c[:, 2].sum(), (c[:, 1] * c[:, 2]).sum() / c[:, 2].sum()
                self.assertLess(abs(pred - act), 0.05, (k, o, pred, act))

    def test_probabilities_are_ordered_and_scoped(self):
        for r in PL:
            if r['f'] & 1:
                self.assertEqual(r['pr'], {}, r['n'])
                continue
            if r['f'] & 2:
                self.assertNotIn('next', r['pr'])
                self.assertNotIn('mlb2', r['pr'])
            if any(m[0] < 2026 for m in r['m']):
                # 3.4.1: the two-season question is only asked of players who have never appeared in MLB,
                # the same rule as the training cohort.
                self.assertNotIn('mlb2', r['pr'], r['n'])
                self.assertTrue(r['f'] & 16, r['n'])
            for k, (p, lo, hi) in r['pr'].items():
                self.assertTrue(0 <= lo <= p <= hi <= 1000, (r['n'], k, p, lo, hi))

    def test_stored_inputs_reproduce_probabilities(self):
        worst = 0
        for r in PL:
            for k, v in r['pr'].items():
                m = P['models'][r['k']][k]
                z = (design_from_record(r, m) - np.array(m['mean'])) / np.array(m['scale'])
                p = 1 / (1 + math.exp(-(m['intercept'] + z @ np.array(m['coef']))))
                worst = max(worst, abs(p - v[0] / 1000))
        self.assertLess(worst, 0.005)

    def test_driver_groups_cover_every_feature(self):
        for k in 'hp':
            for o in OUTS:
                m = P['models'][k][o]
                self.assertEqual(len(m['group']), len(m['features']))
                self.assertTrue(all(0 <= g < len(P['driver_groups'][k]) for g in m['group']))

    def test_shrinkage_constants_come_from_training_seasons(self):
        h = B.add_context(*([B.hit_rates(B.clean(B.load())[0]['MiLB_hitting'])] + list(B.context(B.hit_rates(B.clean(B.load())[0]['MiLB_hitting']), 'h'))), 'h')
        train = B.reliability(h, 'h', last=B.TRAIN_END)
        self.assertEqual(train, P['meta']['reliability']['h'])
        self.assertNotEqual(train, P['meta']['reliability_all']['h'])
        self.assertLess(train['k']['pairs'], P['meta']['reliability_all']['h']['k']['pairs'])

    def test_rookie_limits(self):
        self.assertEqual(P['meta']['rookie_limits'], {'ab': 130, 'ip': 50})


class Translations(unittest.TestCase):
    def test_translated_lines_beat_raw_and_league_average(self):
        for k in 'hp':
            for s, t in P['translations'][k]['test'].items():
                self.assertLess(t['mae_translated'], t['mae_raw'], (k, s))
                self.assertLessEqual(t['mae_translated'], t['mae_league'], (k, s))
                self.assertGreater(t['pairs'], 500)

    def test_mlb_is_harder_in_the_expected_direction(self):
        # Hitters strike out more and walk less in MLB. Pitchers strike out fewer and walk more.
        for k in 'hp':
            for lv, f in P['translations'][k]['factors'].items():
                if f['pairs'] >= 100:
                    self.assertEqual(f['k'] > 1.0, k == 'h', (k, lv, f))
                    self.assertEqual(f['bb'] < 1.0, k == 'h', (k, lv, f))

    def test_mle_only_for_high_a_and_up_with_100(self):
        for r in PL:
            if r['ml']:
                self.assertGreaterEqual(r['ml'][0], 3)
                self.assertGreaterEqual(r['nt'], 100)
                self.assertGreaterEqual(r['lv'], 3)


class PlayerRecords(unittest.TestCase):
    def test_top_level_line_matches_source_rows(self):
        h = B.hit_rates(B.clean(B.load())[0]['MiLB_hitting'])
        sample = [r for r in PL if r['k'] == 'h' and r['nt'] >= 300][:40]
        for r in sample:
            row = h[(h.player_id == r['id']) & (h.season == 2026) & (h.lvl == r['lv'])].iloc[0]
            stored = [x for x in r['h'] if x[0] == 2026 and x[1] == r['lv']][0]
            self.assertEqual(stored[4], int(row.plateAppearances), r['n'])
            self.assertEqual(stored[5], int(round(1000 * row.k)), r['n'])
            self.assertEqual(stored[6], int(round(1000 * row.bb)), r['n'])

    def test_percentiles_and_flags(self):
        for r in PL:
            self.assertTrue(all(v is None or 0 <= v <= 100 for v in r['pc']), r['n'])
            for f in r['fl']:
                self.assertIn(f[0], FLAG_CODES)
                self.assertIn(f[1], (0, 1, 2))
        codes = Counter(f[0] for r in PL for f in r['fl'])
        self.assertTrue(all(codes[c] > 0 for c in ('contact', 'command', 'young', 'old', 'small')), codes)

    def test_comparables_are_historical_and_same_level(self):
        for r in PL:
            self.assertLessEqual(len(r['cp']), 6)
            for i, sim in r['cp']:
                c = P['comps'][i]
                self.assertLessEqual(c[1], 2018)
                self.assertEqual(c[2], r['lv'])
                self.assertTrue(0 < sim <= 100)

    def test_veterans_get_no_comparables(self):
        self.assertTrue(all(not r['cp'] for r in PL if r['f'] & 1))

    def test_league_table_matches_source(self):
        h = B.hit_rates(B.clean(B.load())[0]['MiLB_hitting'])
        x = h[(h.season == 2026) & (h.lvl == 4)]
        k = x.strikeOuts.sum() / x.plateAppearances.sum()
        row = [a for a in P['level_league']['h'] if a[0] == 2026 and a[1] == 4][0]
        self.assertEqual(row[2], int(round(1000 * k)))


class OutsideChecks(unittest.TestCase):
    def test_lahman_and_savant(self):
        self.assertEqual(P['meta']['lahman_check']['checked'], 108)
        self.assertEqual(P['meta']['lahman_check']['checked'], P['meta']['lahman_check']['passed'], [x for x in P['meta']['lahman_check']['rows'] if not x['passed']][:3])
        sv = P['meta']['savant_check']
        self.assertGreater(len(sv), 100)
        self.assertTrue(all(z['passed'] for z in sv), [z for z in sv if not z['passed']][:3])


class Page(unittest.TestCase):
    def test_page_carries_the_same_payload(self):
        html = (ROOT / 'public' / 'prospect-lab.html').read_text(encoding='utf-8')
        m = re.search(r'<script id="lab" type="application/json">(.*?)</script>', html, re.S)
        self.assertIsNotNone(m)
        data = json.loads(m.group(1))
        self.assertEqual(data, P)
        self.assertNotIn('__PAYLOAD__', html)
        self.assertNotIn('/*__JS__*/', html)

    def test_page_build_is_repeatable(self):
        before = (ROOT / 'public' / 'prospect-lab.html').read_bytes()
        B.build_page(P)
        self.assertEqual(hashlib.sha256((ROOT / 'public' / 'prospect-lab.html').read_bytes()).hexdigest(), hashlib.sha256(before).hexdigest())

    def test_dist_and_portable_copies_are_current(self):
        lab = (ROOT / 'public' / 'prospect-lab.html').read_bytes()
        self.assertEqual((ROOT / 'dist' / 'prospect-lab.html').read_bytes(), lab)
        portable = (ROOT / 'dist' / 'player-development-3.5.html').read_text(encoding='utf-8')
        m = re.search(r'<script type="application/json" id="pdp-prospects">(.*?)</script>', portable, re.S)
        self.assertIsNotNone(m)
        self.assertEqual(json.loads(m.group(1)).encode('utf-8'), lab)

    def test_page_text_follows_the_writing_rules(self):
        text = (ROOT / 'src' / 'prospects.js').read_text() + (ROOT / 'src' / 'prospects.html').read_text()
        for w in ('meaningful', 'not only', 'underscore', 'illuminate', 'invaluable', 'pivotal', 'deep knowledge', 'deep understanding'):
            self.assertNotIn(w, text.lower(), w)


if __name__ == '__main__':
    unittest.main()
