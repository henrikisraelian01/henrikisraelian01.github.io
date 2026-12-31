"""Reconcile the participation outcome and reproduce the held-out and live fits.

Run after build_prospects.py. The second count below groups raw rows by player
and season independently of participation(), including games without PA or BF.
Only the audit ever reconstructs the old, filtered outcome.
"""
import json
import numpy as np
import pandas as pd
from sklearn.metrics import log_loss, roc_auc_score, brier_score_loss
import build_prospects as B
import development as D


def count_source(src, cleaned):
    rows, legacy = [], set()
    for name, d in src.items():
        hit = name.endswith('_hitting')
        volume = 'plateAppearances' if hit else 'battersFaced'
        games = 'gamesPlayed' if hit else 'gamesPitched'
        valid = d.player_id.gt(0) & d.reported_league_id.ne(B.MEX) & d.sport_id.isin(B.RANK)
        rows.append(d.loc[valid, ['player_id', 'season']].assign(
            games=d[games].fillna(0), volume=d[volume].fillna(0)))
        old = cleaned[name]
        if name.startswith('MLB_'):
            old = old[old[volume] > 0]
        legacy.update(zip(old.player_id, old.season))
    totals = pd.concat(rows).groupby(['player_id', 'season']).sum()
    counts = set(totals.index[totals.volume > 0])
    recorded = counts | set(totals.index[totals.games > 0])
    assert legacy <= counts <= recorded
    assert recorded == B.participation(src)[0], 'Appearance index differs from grouped raw records'
    return legacy, counts, recorded


def check_group(kind, d, mh, mp, sets, payload):
    legacy, counts, recorded = sets
    lg, lv = B.context(d, kind)
    d = B.add_context(d, lg, lv, kind)
    d = B.shrink(d, B.reliability(d, kind, last=B.TRAIN_END), kind)
    s, mlb = B.player_seasons(d, mh, mp, kind)
    s = D.add_next(B.outcomes(s, mlb, kind), d, kind, recorded)
    X = D.dev_design(s, kind)
    eligible = ~s.veteran & ~s.censored
    fit = eligible & s.season.between(2006, 2025) & ~s.season.isin([2019, 2020])
    train = fit & (s.season <= 2016)
    valid = fit & s.season.between(2017, 2018)
    test = fit & s.season.between(2021, 2025)
    score = eligible & (s.season == B.CURRENT)
    assert fit.equals(s.c_exit) and score.equals(s.s_exit)
    assert s.loc[s.season.isin([2019, B.CURRENT]), 'exit'].isna().all()
    assert ((train.astype(int) + valid + test) == fit.astype(int)).all()
    follows = pd.MultiIndex.from_arrays([s.player_id, s.season + 1])
    old, vol, y = [(~follows.isin(universe)).astype(int) for universe in sets]
    np.testing.assert_array_equal(y[fit], s.loc[fit, 'exit'])
    splits = {}
    for label, mask in [('train', train), ('validation', valid), ('test', test), ('all_fit', fit)]:
        splits[label] = dict(n=int(mask.sum()), previous_absences=int(old[mask].sum()),
                             corrected_absences=int(y[mask].sum()), recovered=int((old-y)[mask].sum()),
                             via_pa_or_bf=int((old-vol)[mask].sum()), games_only=int((vol-y)[mask].sum()))
    stored = payload['dev']['eval'][kind]['exit']
    rows = {}
    for tag, labels, design in [('previous', old, X), ('level_age', y, X[B.BASE_COLS]), ('corrected', y, X)]:
        m = B._fit_lr(design[train], labels[train])
        pred = B._pred_lr(m, design[test])
        actual = labels[test]
        rows[tag] = dict(auc=round(float(roc_auc_score(actual, pred)), 6),
                         logloss=round(float(log_loss(actual, pred)), 6),
                         brier=round(float(brier_score_loss(actual, pred)), 6),
                         observed=round(float(actual.mean()), 6), predicted=round(float(pred.mean()), 6))
        if tag != 'previous':
            key = 'model' if tag == 'corrected' else 'level_age'
            for split, mask in [('valid', valid), ('test', test)]:
                prob = B._pred_lr(m, design[mask])
                summary = stored[split]
                assert summary['events'] == int(y[mask].sum()) and summary['n'] == int(mask.sum())
                for metric, fn, digits in [('auc', roc_auc_score, 4), ('logloss', log_loss, 5),
                                           ('brier', brier_score_loss, 6)]:
                    assert round(float(fn(y[mask], prob)), digits) == summary[metric][key], (kind, split, metric)
        if tag == 'corrected':
            by_season = {}
            for year in range(2021, 2026):
                sub = s.season[test].to_numpy() == year
                by_season[year] = dict(n=int(sub.sum()), observed=round(float(actual[sub].mean()), 6),
                                       predicted=round(float(pred[sub].mean()), 6),
                                       auc=round(float(roc_auc_score(actual[sub], pred[sub])), 6))
    # 2026 forecasts use all eligible past seasons, including the evaluation years.
    live = B._pred_lr(B._fit_lr(X[fit], y[fit]), X[score])
    previous = B._pred_lr(B._fit_lr(X[fit], old[fit]), X[score])
    saved = {r['id']: r['rk'][0] for r in payload['players'] if r['k'] == kind and r['rk'][0] is not None}
    assert saved == {int(pid): round(float(p)*1000) for pid, p in zip(s.player_id[score], live)}
    return dict(splits=splits, test=rows, corrected_test_by_season=by_season,
                live_scores_checked=len(saved), mean_absolute_change_points=round(float(np.mean(abs(live-previous))*100), 5))


def main():
    payload = json.loads((B.OUT / 'payload.json').read_text())
    src = B.load()
    cleaned, _ = B.clean(src)
    sets = count_source(src, cleaned)
    mh, mp = B.hit_rates(cleaned['MLB_hitting']), B.pit_rates(cleaned['MLB_pitching'])
    audit = dict(definition='No recorded MLB or affiliated MiLB appearance in the following season',
                 source_rows=sum(map(len, src.values())), previous_player_seasons=len(sets[0]),
                 recorded_player_seasons=len(sets[2]), recovered_player_seasons=len(sets[2]-sets[0]),
                 note='Previous metrics use the old labels. Compare corrected metrics against level_age on the same corrected labels.',
                 groups={})
    for kind, d in [('h', B.hit_rates(cleaned['MiLB_hitting'])), ('p', B.pit_rates(cleaned['MiLB_pitching']))]:
        audit['groups'][kind] = check_group(kind, d, mh, mp, sets, payload)
    (B.OUT / 'participation_audit.json').write_text(json.dumps(audit, indent=2, allow_nan=False) + '\n')
    print('All validation, test and live forecasts reconciled.')


if __name__ == '__main__':
    main()
