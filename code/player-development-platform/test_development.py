"""Tests for the 3.5 development planning features (development.py and its part of the payload).

Run with:  python -m unittest test_development -v
Needs the outputs of `python build_prospects.py`.
"""
import json
import unittest
from pathlib import Path

import numpy as np

import build_prospects as B
import development as DV

ROOT = Path(__file__).resolve().parent
P = json.loads((ROOT / 'data' / 'prospects' / 'payload.json').read_text())
DEV = P['dev']
PL = P['players']
KEYS = ('exit', 'decline', 'breakout')


class Participation(unittest.TestCase):
    def test_games_and_role_changes_survive_performance_filters(self):
        import pandas as pd
        def rows(role, values):
            stats = ['gamesPlayed', 'plateAppearances'] if role == 'h' else ['gamesPitched', 'battersFaced']
            return pd.DataFrame(values, columns=['player_id', 'lvl', 'reported_league_id'] + stats).assign(season=2025)
        raw = {
            'MiLB_hitting': rows('h', [(1, 2, 1, 1, 0), (1, 4, 1, 1, 0), (2, 3, 1, 1, 1),
                                       (-1, 2, 1, 3, 4), (3, 5, B.MEX, 4, 6), (4, 2, 1, 0, 0),
                                       (5, None, 1, 10, 24), (6, 0, 1, 0, 1)]).assign(position='P'),
            'MiLB_pitching': rows('p', [(2, 5, 1, 1, 0), (7, 3, 1, 1, 1)]).assign(position='SS'),
            'MLB_hitting': rows('h', [(1, 6, 1, 1, 0)]),
            'MLB_pitching': rows('p', [(8, 6, 1, 1, 0), (9, 6, 1, 0, 1)])
        }
        present, minor, mlb = B.participation(raw)
        self.assertEqual(present, {(i, 2025) for i in [1, 2, 6, 7, 8, 9]})
        self.assertEqual(minor, {(1, 2025): 4, (2, 2025): 5, (6, 2025): 0, (7, 2025): 3})
        self.assertEqual(mlb, {(1, 2025), (8, 2025), (9, 2025)})
        self.assertEqual(DV.state_of(1, 2025, minor, mlb, present), 6)
        self.assertEqual(DV.state_of(2, 2025, minor, mlb, present), 5)

    def test_observation_window_and_missing_seasons(self):
        import pandas as pd
        s = pd.DataFrame(dict(player_id=[1, 1, 2, 1], season=[2019, 2025, 2025, B.CURRENT], lvl=3,
                              ops_i_raw=100, veteran=False, censored=False, n_top=100,
                              **{k: 100 for k in B.PERF_H}))
        present = {(1, 2026)}
        out = DV.add_next(s, s.assign(lg_babip=0.3), 'h', present)
        self.assertEqual(out.c_exit.tolist(), [False, True, True, False])
        self.assertEqual(out.s_exit.tolist(), [False, False, False, True])
        self.assertEqual(out.loc[out.c_exit, 'exit'].tolist(), [0, 1])
        self.assertTrue(out.loc[~out.c_exit, 'exit'].isna().all())
        self.assertEqual(DV.comp_path(1, 2018, {}, {(1, 2021)}, {(1, 2021)}), [-1, None, 6, -1, -1])
        self.assertIsNone(DV.state_of(1, B.CURRENT + 1, {}, set(), set()))

    def test_appearance_audit_reconciles_training_and_holdout(self):
        audit = json.loads((B.OUT / 'participation_audit.json').read_text())
        self.assertEqual(audit['recorded_player_seasons'], 169952)
        self.assertEqual(audit['recovered_player_seasons'], 219)
        for kind, changes in [('h', (58, 6, 24)), ('p', (32, 3, 1))]:
            a = audit['groups'][kind]
            splits = a['splits']
            self.assertEqual(tuple(splits[k]['recovered'] for k in ('train', 'validation', 'test')), changes)
            fit = DEV['models'][kind]['exit']
            self.assertEqual(fit['events'], splits['all_fit']['corrected_absences'])
            self.assertEqual(fit['fit_rows'], sum(splits[k]['n'] for k in ('train', 'validation', 'test')))
            self.assertEqual(a['live_scores_checked'], sum(r['k'] == kind and r['rk'][0] is not None for r in PL))
            t = DEV['eval'][kind]['exit']['test']
            self.assertEqual(t['events'], splits['test']['corrected_absences'])
            self.assertLess(t['brier']['model'], t['brier']['level_age'])
            self.assertAlmostEqual(t['auc']['model'], a['test']['corrected']['auc'], places=4)

    def test_case_study_inputs_match_appearances_and_paths(self):
        cases = json.loads((ROOT / 'case_studies.json').read_text())
        for name, player_id, estimate, absent in [('case1', 825761, 2.9, 19), ('case2', 694385, 15.7, 146)]:
            case = cases[name]
            record = next(r for r in PL if r['id'] == player_id and r['k'] == 'h')
            self.assertEqual(record['rk'][0] / 10, estimate)
            self.assertEqual(case['risk']['exit'], estimate)
            n, *paths = DEV['pathways']['h'][case['pathway']['key']]
            self.assertEqual(paths[0][0], absent)
            for i, row in enumerate(paths, 1):
                self.assertEqual(sum(row), n)
                self.assertEqual(case['pathway']['offsets'][str(i)]['no recorded appearance'], round(100 * row[0] / n, 1))


class Models(unittest.TestCase):
    def test_each_model_beats_level_and_age_on_unseen_seasons(self):
        for k in 'hp':
            for key in KEYS:
                t = DEV['eval'][k][key]['test']
                self.assertGreater(t['auc']['model'], t['auc']['level_age'], (k, key))
                self.assertLess(t['logloss']['model'], t['logloss']['level_age'], (k, key))
                self.assertGreater(t['gain_lo'], 0, (k, key))
                self.assertGreaterEqual(t['top50']['model'], t['top50']['level_age'], (k, key))

    def test_calibrated_on_average(self):
        for k in 'hp':
            for key in KEYS:
                c = np.array(DEV['eval'][k][key]['test']['calibration'])
                pred, act = (c[:, 0] * c[:, 2]).sum() / c[:, 2].sum(), (c[:, 1] * c[:, 2]).sum() / c[:, 2].sum()
                # The pitcher participation model, fit on 2006-2016, runs about 4 points high on 2021-2025 (see the Validation page).
                self.assertLess(abs(pred - act), 0.05, (k, key, pred, act))

    def test_estimates_follow_the_cohort_rules(self):
        for r in PL:
            ex, de, br = r['rk']
            if r['f'] & 1 or r['f'] & 32:
                self.assertEqual(r['rk'], [None, None, None], r['n'])
                continue
            self.assertIsNotNone(ex, r['n'])
            if r['nt'] < 150:
                self.assertIsNone(de, r['n'])
                self.assertIsNone(br, r['n'])
            for v in r['rk']:
                self.assertTrue(v is None or 0 <= v <= 1000)

    def test_mlb_players_are_not_flagged_as_exits(self):
        # 3.5 adds MLB time to the risk models. Players who spent 2026 in MLB should rarely look like exits.
        mlb = [r['rk'][0] / 1000 for r in PL if r['f'] & 2 and r['rk'][0] is not None]
        rest = [r['rk'][0] / 1000 for r in PL if not r['f'] & 2 and r['rk'][0] is not None]
        self.assertLess(np.mean(mlb), np.mean(rest))


class Tables(unittest.TestCase):
    def test_pathways(self):
        for k in 'hp':
            self.assertGreater(len(DEV['pathways'][k]), 50)
            for key, (n, *rows) in DEV['pathways'][k].items():
                lv, ab, tr = map(int, key.split('|'))
                self.assertTrue(0 <= lv <= 5 and 0 <= ab <= 5 and 0 <= tr <= 2)
                self.assertGreaterEqual(n, 40)
                self.assertEqual(len(rows), 3)
                for cnt in rows:
                    self.assertEqual(len(cnt), 5)
                    self.assertLessEqual(sum(cnt), n)
                if lv == 5:
                    self.assertEqual(sum(c[3] for c in rows), 0, key)     # nothing above Triple-A but MLB

    def test_comparable_paths(self):
        for c in P['comps']:
            path = c[15]
            self.assertEqual(len(path), 5)
            self.assertTrue(all(v is None or -1 <= v <= 6 for v in path))
            if c[9] is not None and c[9] <= c[1] + 5 and c[9] > c[1] and c[9] != 2020:
                self.assertEqual(path[c[9] - c[1] - 1], 6, c[0])       # his MLB debut season shows as MLB

    def test_change_and_benchmark_quantiles_are_ordered(self):
        for k in 'hp':
            for m, byl in DEV['changes'][k].items():
                for lv, z in byl.items():
                    self.assertEqual(len(z['q']), 99)
                    self.assertTrue(np.all(np.diff(z['q']) >= 0), (k, m, lv))
                    self.assertGreaterEqual(z['n'], 100)
            for m, byl in DEV['bench'][k].items():
                for lv, q in byl.items():
                    self.assertEqual(len(q), 19)
                    self.assertTrue(np.all(np.diff(q) >= 0), (k, m, lv))

    def test_achievement_rates_rise_with_the_starting_decile(self):
        for k in 'hp':
            for m, byl in DEV['achieve'][k].items():
                for lv, rows in byl.items():
                    p = [x[1] for x in rows if x[1] is not None]
                    if len(p) >= 8:
                        self.assertLess(p[0], p[-1], (k, m, lv))

    def test_depth_chart_data(self):
        dp = DEV['depth']
        self.assertEqual(dp['unmatched'], [])
        self.assertGreater(len(dp['hitters']), 500)
        self.assertGreater(len(dp['pitchers']), 600)
        self.assertTrue(all(x[0] in P['meta']['orgs'] for x in dp['hitters'] + dp['pitchers']))
        self.assertEqual({x[0] for x in dp['hitters']}, set(P['meta']['orgs']))
        self.assertTrue(0.6 < dp['lg_ops'] < 0.8 and 3 < dp['lg_era'] < 5.5)
        self.assertTrue({'C', 'MI', 'CI', 'OF'} <= set(dp['pos_ops']))
        self.assertLess(dp['pos_ops']['C'], dp['pos_ops']['CI'])

    def test_pace(self):
        self.assertTrue(350 < DEV['pace']['h'] < 600)
        self.assertTrue(300 < DEV['pace']['SP'] < 600)
        self.assertTrue(100 < DEV['pace']['RP'] < DEV['pace']['SP'])


class Validation(unittest.TestCase):
    def test_every_flag_is_tested(self):
        for k in 'hp':
            codes = {v['code'] for v in DEV['flagval'][k]}
            expected = {'contact', 'discipline', 'power', 'power_drop', 'babip', 'speed', 'promote'} if k == 'h' else {'command', 'bats', 'hr', 'luck', 'innings', 'promote'}
            self.assertTrue(expected | {'old', 'young', 'small'} <= codes, (k, codes))
            for v in DEV['flagval'][k]:
                self.assertIn(v['verdict'], ('Supported', 'Not clear', 'Contradicted'))
                self.assertLessEqual(v['lo'], v['diff'])
                self.assertLessEqual(v['diff'], v['hi'])
                self.assertGreaterEqual(v['n'], 30)

    def test_no_flag_on_profiles_is_contradicted_by_history(self):
        for k in 'hp':
            bad = [v['code'] for v in DEV['flagval'][k] if v['verdict'] == 'Contradicted']
            self.assertEqual(bad, [], k)

    def test_power_drop_compares_the_same_level(self):
        for r in PL:
            if r['k'] == 'h' and any(f[0] == 'power_drop' for f in r['fl']):
                levels = {h[1] for h in r['h'] if h[0] == B.CURRENT - 1 and h[4] >= 200}
                self.assertIn(r['lv'], levels, r['n'])

    def test_benchmarks_are_tested(self):
        for k in 'hp':
            self.assertEqual({v['metric'] for v in DEV['benchval'][k]}, {m[0] for m in DV.METRICS[k]})

    def test_bootstrap_range_brackets_a_known_difference(self):
        import pandas as pd
        rng = np.random.default_rng(1)
        n = 4000
        df = pd.DataFrame(dict(player_id=np.arange(n) // 2, s=rng.integers(0, 4, n), f=rng.integers(0, 2, n)))
        df['y'] = (rng.random(n) < 0.2 + 0.1 * df.f).astype(float)
        r = DV._strat_diff(df, 'f', 'y', ['s'], 1, np.random.default_rng(2), reps=300)
        self.assertTrue(r['lo'] < 0.1 < r['hi'])
        self.assertEqual(r['verdict'], 'Supported')


class FlagRules(unittest.TestCase):
    def test_historical_flags_match_the_profile_flags_for_2026(self):
        """development.flag_frame must give the same flags as build_prospects.priorities on the 2026 players."""
        src = B.load()
        res, _ = B.clean(src)
        h = B.hit_rates(res['MiLB_hitting'])
        lg, lv = B.context(h, 'h')
        h = B.add_context(h, lg, lv, 'h')
        h = B.shrink(h, B.reliability(h, 'h', last=B.TRAIN_END), 'h')
        mh, mp = B.hit_rates(res['MLB_hitting']), B.pit_rates(res['MLB_pitching'])
        s, mlb = B.player_seasons(h, mh, mp, 'h')
        s = B.outcomes(s, mlb, 'h')
        present, _, _ = B.participation(src)
        s = DV.add_next(s, h, 'h', present)
        pc = DV.pct_all(s, 'h')
        F = DV.flag_frame(s, pc, 'h')
        now = s.season == B.CURRENT
        stored = {r['id']: {f[0] for f in r['fl']} for r in PL if r['k'] == 'h'}
        diff = 0
        for ix in s.index[now]:
            got = {c for c in F.columns if F.loc[ix, c]}
            if got != stored.get(int(s.loc[ix, 'player_id']), got):
                diff += 1
        self.assertEqual(diff, 0)


if __name__ == '__main__':
    unittest.main()
