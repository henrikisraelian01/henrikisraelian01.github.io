"""Development planning and decision support for the 3.5 prospect lab.

Everything here works from the same season snapshots as the readiness model in build_prospects.py
(one row per player and season, at his highest level) and follows the same rules for testing:
fit on 2006-2016, tune on 2017-2018, test on 2021 onward, and leave 2019 out because 2020 had
no minor league season. The pieces:

- next-season outcomes: no recorded appearance, a production decline, a breakout
- three logistic models for those outcomes, each tested against a level-and-age rule
- historical pathways: where players at each level, age and production tier were 1-3 seasons later
- later paths for every comparable player
- season-to-season change distributions, used to judge how realistic a simulated change is
- 2026 benchmark distributions and the historical chance of reaching each benchmark
- a historical test of every development flag and of the plan benchmarks
- 2026 MLB incumbents by club and position, for depth charts
"""
import numpy as np
import pandas as pd

import build_prospects as B

BINS = [-99, -2, -1, 0, 1, 2, 99]
BIN_LAB = ['2+ younger', '1-2 younger', '0-1 younger', '0-1 older', '1-2 older', '2+ older']
DECLINE = dict(h=-15, p=-3)          # OPS+ points for hitters, K-BB% points for pitchers
BREAK = dict(h=dict(below=110, reach=120, gain=20, n=200), p=dict(below=3, reach=5, gain=4, n=150))
METRICS = dict(h=[('k', 'k_raw', -1, 'Strikeout rate'), ('bb', 'bb_raw', 1, 'Walk rate'), ('iso', 'iso_raw', 1, 'Isolated power')],
               p=[('k', 'k_raw', 1, 'Strikeout rate'), ('bb', 'bb_raw', -1, 'Walk rate'), ('hr', 'hr_raw', -1, 'Home runs per batter faced')])
BENCH_PCT = 60
RNG_SEED = 35


# ----------------------------------------------------------------------------- next-season outcomes
def production(s, d, kind):
    """League-relative production at the top level: OPS+ for hitters, K-BB% above league (points) for pitchers."""
    if kind == 'h':
        return s.ops_i_raw.astype(float)
    top = d.loc[d.groupby(['player_id', 'season']).lvl.idxmax()].set_index(['player_id', 'season'])
    lg = s.set_index(['player_id', 'season']).index.map(top.lg_kbb)
    return pd.Series(100 * (s.kbb_raw.to_numpy() - np.asarray(lg, float)), index=s.index)


def add_next(s, d, kind, present):
    """Next-season level, sample and production, and the three new outcomes.

    `present` holds every (player, season) with a minor league or MLB appearance, across all four raw leaderboards.
    """
    s = s.copy()
    s['pv'] = production(s, d, kind)
    if kind == 'h':
        top = d.loc[d.groupby(['player_id', 'season']).lvl.idxmax()].set_index(['player_id', 'season'])
        s['lg_babip_top'] = np.asarray(s.set_index(['player_id', 'season']).index.map(top.lg_babip), float)
    nx = s[['player_id', 'season', 'lvl', 'n_top', 'pv']].assign(season=s.season - 1).rename(
        columns={'lvl': 'lvl_n', 'n_top': 'n_n', 'pv': 'pv_n'})
    s = s.merge(nx, on=['player_id', 'season'], how='left')
    # 'exit' is the legacy storage key for no recorded appearance. No 2020
    # minor season and no follow-up for current profiles: leave these unknown.
    observed = (s.season != 2019) & (s.season < B.CURRENT)
    following = zip(s.player_id, s.season + 1)
    s['exit'] = pd.Series([int(key not in present) for key in following], index=s.index).where(observed)
    base = ~s.veteran & ~s.censored & observed
    s['c_exit'] = base
    s['c_decline'] = base & (s.n_top >= 150) & (s.n_n >= 150)
    s['y_decline'] = ((s.pv_n - s.pv) <= DECLINE[kind]).astype(int)
    b = BREAK[kind]
    s['c_breakout'] = base & (s.n_top >= 150) & (s.pv < b['below'])
    s['y_breakout'] = ((s.n_n >= b['n']) & (s.lvl_n >= s.lvl) & (s.pv_n >= b['reach']) & ((s.pv_n - s.pv) >= b['gain'])).astype(int)
    # cohort rules for scoring 2026 (no outcome yet)
    now = (s.season == B.CURRENT) & ~s.veteran & ~s.censored
    s['s_exit'] = now
    s['s_decline'] = now & (s.n_top >= 150)
    s['s_breakout'] = now & (s.n_top >= 150) & (s.pv < b['below'])
    # change since last season, on the shrunk marks the model uses
    perf = B.PERF_H if kind == 'h' else B.PERF_P
    pv = s[['player_id', 'season'] + perf].assign(season=s.season + 1)
    s = s.merge(pv, on=['player_id', 'season'], how='left', suffixes=('', '_prev'))
    return s


def dev_design(s, kind):
    X = B.design(s, kind)
    perf = B.PERF_H if kind == 'h' else B.PERF_P
    for c in perf:
        X['d_' + c] = ((s[c] - s[c + '_prev']) / 100).fillna(0).clip(-1.5, 1.5)
    X['has_prev'] = s[perf[0] + '_prev'].notna().astype(float)
    # how far the raw line runs ahead of the sample-size-adjusted one
    if kind == 'h':
        X['luck_ops'] = ((s.ops_i_raw - s.ops_top) / 100).fillna(0).clip(-2, 2)
        X['luck_babip'] = ((100 * s.babip_raw / s.lg_babip_top - s.babip_top) / 100).fillna(0).clip(-2, 2)
    else:
        X['luck_era'] = ((s.era_raw - s.fip_raw) / 3).fillna(0).clip(-3, 3)
        X['pv_raw'] = (s.pv / 10).fillna(0).clip(-3, 3)
    X['age'] = s.age.fillna(s.loc[s.season <= B.TRAIN_END, 'age'].median())
    # MLB time this season and before it. Without these, a player who spent most of the season in MLB looks
    # like a fringe minor leaguer with a small sample.
    vol = s.mlb_pa if kind == 'h' else s.mlb_bf
    X['mlb_now'] = s.mlb_any.astype(float)
    X['log_mlb_vol'] = np.log1p(vol.fillna(0))
    X['mlb_before'] = (s.mlb_seasons_before > 0).astype(float)
    X['log_mlb_before'] = np.log1p((s.ab_before if kind == 'h' else s.outs_before).fillna(0))
    return X


DEV_OUT = {
    'exit': dict(c='c_exit', y='exit', s='s_exit', label='No recorded appearance next season'),
    'decline': dict(c='c_decline', y='y_decline', s='s_decline', label='Production falls next season'),
    'breakout': dict(c='c_breakout', y='y_breakout', s='s_breakout', label='Breaks out next season'),
}


def fit_dev(s, kind):
    """Evaluate each model on unseen seasons, then refit on every season with an outcome and score 2026."""
    from sklearn.metrics import roc_auc_score
    rng = np.random.default_rng(RNG_SEED)
    X = dev_design(s, kind)
    base_cols = B.BASE_COLS
    ev, pred, models = {}, {}, {}
    for key, o in DEV_OUT.items():
        c = s[o['c']]
        y = s[o['y']].to_numpy()
        tr, va, te = c & (s.season <= B.TRAIN_END), c & s.season.between(*B.VALID), c & s.season.between(2021, 2025)
        m = B._fit_lr(X[tr], y[tr])
        b = B._fit_lr(X.loc[tr, base_cols], y[tr])
        r = dict(label=o['label'], train=int(tr.sum()), train_rate=round(float(y[tr].mean()), 4))
        for name, mask in (('valid', va), ('test', te)):
            yy = y[mask]
            p = B._pred_lr(m, X[mask]); pb = B._pred_lr(b, X.loc[mask, base_cols])
            lm, lb = B._ll(yy, p), B._ll(yy, pb)
            out = dict(n=int(mask.sum()), rate=round(float(yy.mean()), 4),
                       auc=dict(level_age=round(float(roc_auc_score(yy, pb)), 4), model=round(float(roc_auc_score(yy, p)), 4)),
                       logloss=dict(level_age=round(float(lb.mean()), 5), model=round(float(lm.mean()), 5)))
            out['gain_lo'], out['gain_hi'] = B._boot(lb - lm, s.loc[mask, 'player_id'].to_numpy(), rng)
            if key == 'exit':
                out['events'] = int(yy.sum())
                out['mean_prediction'] = round(float(p.mean()), 6)
                out['brier'] = dict(level_age=round(float(np.mean((pb - yy) ** 2)), 6),
                                    model=round(float(np.mean((p - yy) ** 2)), 6))
            if name == 'test':
                out['calibration'] = B._calib(yy, p)
                # how many of the 50 highest-rated players each test season reached the outcome, against the simpler rule
                sea = s.loc[mask, 'season'].to_numpy()
                hits_m, hits_b, tot = 0, 0, 0
                for yv in sorted(set(sea)):
                    k = sea == yv
                    n = min(50, int(k.sum()))
                    hits_m += int(yy[k][np.argsort(-p[k])[:n]].sum())
                    hits_b += int(yy[k][np.argsort(-pb[k])[:n]].sum())
                    tot += n
                out['top50'] = dict(model=round(hits_m / tot, 4), level_age=round(hits_b / tot, 4), seasons=len(set(sea)), players=tot)
            r[name] = out
        ev[key] = r
        fit = c & (s.season < B.CURRENT)
        mf = B._fit_lr(X[fit], y[fit])
        sc = s[o['s']]
        pred[key] = pd.Series(B._pred_lr(mf, X[sc]), index=s.index[sc])
        models[key] = dict(fit_rows=int(fit.sum()), rate=round(float(y[fit].mean()), 4))
        if key == 'exit':
            models[key].update(events=int(y[fit].sum()), scored=int(sc.sum()))
    return ev, pred, models


# ----------------------------------------------------------------------------- historical percentiles and tiers
def pct_all(s, kind):
    """Each measure's percentile within its level and season, against peers with 100+ PA or BF (as the page does for 2026)."""
    defs = B.PCT_H if kind == 'h' else B.PCT_P
    out = pd.DataFrame(index=s.index)
    for key, col, sign, *_ in defs:
        res = pd.Series(np.nan, index=s.index)
        for (_, _), g in s.groupby(['season', 'lvl']):
            peers = np.sort((g.loc[g.n_top >= B.MIN_PCT, col].dropna().to_numpy() * sign))
            if len(peers) < 20:
                continue
            v = g[col].to_numpy() * sign
            lo = np.searchsorted(peers, v, 'left'); hi = np.searchsorted(peers, v, 'right')
            pc = 100 * (lo + 0.5 * (hi - lo)) / len(peers)
            pc[~np.isfinite(v)] = np.nan
            res[g.index] = pc
        out[key] = res
    return out


def tiers(s, pc, kind):
    prod = pc['production'] if kind == 'h' else pc['kbb']
    tier = pd.cut(prod, [-1, 100 / 3, 200 / 3, 101], labels=[0, 1, 2]).astype(float)
    agebin = pd.cut(s.age_rel, BINS, labels=list(range(6))).astype(float)
    return tier, agebin


# ----------------------------------------------------------------------------- pathways
def state_of(pid, y, lvl_of, mlb_any, present):
    if (pid, y) in mlb_any:
        return 6
    if (pid, y) in lvl_of:
        return int(lvl_of[(pid, y)])
    if y == 2020:
        return None             # no minor league season
    if y > B.CURRENT:
        return None
    return -1 if (pid, y) not in present else None


def pathways(s, kind, tier, agebin, lvl_any, mlb_any, present):
    """Where 2006-2016 players were one, two and three seasons later, by level, age for level and production tier."""
    h = s[~s.veteran & ~s.censored & (s.season <= 2016) & tier.notna() & agebin.notna()]
    out = {}
    for (lv, ab, tr), g in h.groupby([h.lvl, agebin[h.index], tier[h.index]]):
        if len(g) < 40:
            continue
        rows = []
        for off in (1, 2, 3):
            cnt = [0, 0, 0, 0, 0]          # no recorded appearance, same or lower, up one, up two or more, MLB
            for pid, y in zip(g.player_id, g.season):
                st = state_of(pid, y + off, lvl_any, mlb_any, present)
                if st is None:
                    continue
                if st == -1:
                    cnt[0] += 1
                elif st == 6:
                    cnt[4] += 1
                elif st <= lv:
                    cnt[1] += 1
                elif st == lv + 1 or (lv == 0 and st <= 2):
                    cnt[2] += 1      # Rookie to Single-A counts as one step (short-season A sat between them until 2019)
                else:
                    cnt[3] += 1
            rows.append(cnt)
        out[f'{int(lv)}|{int(ab)}|{int(tr)}'] = [int(len(g))] + rows
    return out


def comp_path(pid, season, lvl_any, mlb_any, present):
    return [state_of(pid, season + off, lvl_any, mlb_any, present) for off in (1, 2, 3, 4, 5)]


# ----------------------------------------------------------------------------- change distributions and benchmarks
def change_quantiles(s, kind):
    """Season-to-season change in each raw rate for players who stayed at the same level with 150+ both seasons."""
    cols = ['player_id', 'season', 'lvl', 'n_top'] + [m[1] for m in METRICS[kind]]
    nx = s[cols].assign(season=s.season - 1)
    p = s[cols + ['veteran']].merge(nx, on=['player_id', 'season'], suffixes=('', '_n'))
    p = p[(p.lvl == p.lvl_n) & (p.n_top >= 150) & (p.n_top_n >= 150) & ~p.veteran]
    out = {}
    for key, col, *_ in METRICS[kind]:
        out[key] = {}
        for lv, g in p.groupby('lvl'):
            dlt = (g[col + '_n'] - g[col]).dropna().to_numpy()
            if len(dlt) >= 100:
                out[key][str(int(lv))] = dict(n=int(len(dlt)), q=[round(float(v), 4) for v in np.percentile(dlt, np.arange(1, 100))])
    return out


def benchmarks(s, kind):
    """2026 distribution of each benchmark measure at each level (players with 100+ PA or BF)."""
    now = s[(s.season == B.CURRENT) & (s.n_top >= B.MIN_PCT)]
    out = {}
    for key, col, *_ in METRICS[kind]:
        out[key] = {str(int(lv)): [round(float(v), 4) for v in np.percentile(g[col].dropna(), np.arange(5, 100, 5))]
                    for lv, g in now.groupby('lvl') if g[col].notna().sum() >= 30}
    return out


def achieve_table(s, pc, kind):
    """Historical chance of reaching the 60th percentile of the level on a measure the next season,
    by the decile a player started from. Uses consecutive seasons with 150+ in both, 2006-2025."""
    keymap = dict(h=dict(k='contact', bb='discipline', iso='power'), p=dict(k='strikeouts', bb='control', hr='hr'))[kind]
    t = s[['player_id', 'season', 'lvl', 'n_top', 'veteran']].copy()
    for m, pk in keymap.items():
        t['pc_' + m] = pc[pk]
    nx = t[['player_id', 'season', 'n_top'] + ['pc_' + m for m in keymap]].assign(season=t.season - 1)
    p = t.merge(nx, on=['player_id', 'season'], suffixes=('', '_n'))
    p = p[(p.n_top >= 150) & (p.n_top_n >= 150) & ~p.veteran]
    out = {}
    for m in keymap:
        out[m] = {}
        for lv, g in p.groupby('lvl'):
            dec = (g['pc_' + m] // 10).clip(0, 9)
            row = []
            for dd in range(10):
                k = dec == dd
                row.append([int(k.sum()), round(float((g.loc[k, 'pc_' + m + '_n'] >= BENCH_PCT).mean()), 4) if k.sum() >= 25 else None])
            out[m][str(int(lv))] = row
    return out


# ----------------------------------------------------------------------------- validation of flags and benchmarks
def _strat_diff(df, flag, y, strata, expected, rng, reps=1000):
    """Flagged minus unflagged mean of y within strata, averaged with the flagged counts as weights.
    The 95% range comes from a Poisson bootstrap over players, so a player's seasons move together."""
    df = df[[flag, y, 'player_id'] + strata].dropna()
    if df[flag].sum() < 30:
        return None
    sid = df.groupby(strata, sort=False).ngroup().to_numpy()
    f = df[flag].to_numpy().astype(bool)
    yy = df[y].to_numpy().astype(float)
    pid = pd.factorize(df.player_id)[0]

    def est(w):
        S = sid.max() + 1
        nf = np.bincount(sid, weights=w * f, minlength=S); nu = np.bincount(sid, weights=w * ~f, minlength=S)
        sf = np.bincount(sid, weights=w * f * yy, minlength=S); su = np.bincount(sid, weights=w * ~f * yy, minlength=S)
        ok = (nf > 0) & (nu > 0)
        if not ok.any():
            return np.nan, np.nan, np.nan
        mf, mu = sf[ok] / nf[ok], su[ok] / nu[ok]
        wt = nf[ok] / nf[ok].sum()
        return float((wt * (mf - mu)).sum()), float((wt * mf).sum()), float((wt * mu).sum())

    d0, mf, mu = est(np.ones(len(yy)))
    boots = []
    for _ in range(reps):
        wp = rng.poisson(1.0, pid.max() + 1)
        boots.append(est(wp[pid].astype(float))[0])
    lo, hi = np.nanpercentile(boots, [2.5, 97.5])
    verdict = 'Supported' if (lo > 0 if expected > 0 else hi < 0) else ('Contradicted' if (hi < 0 if expected > 0 else lo > 0) else 'Not clear')
    return dict(n=int(f.sum()), compared=int((~f).sum()), flagged=round(mf, 4), others=round(mu, 4), diff=round(d0, 4),
                lo=round(float(lo), 4), hi=round(float(hi), 4), expected=expected, verdict=verdict)


def flag_frame(s, pc, kind):
    """The page's development flags applied to every historical season (same rules as build_prospects.priorities)."""
    n = s.n_top
    F = pd.DataFrame(index=s.index)
    prev = s[['player_id', 'season', 'lvl', 'n_top', 'iso_top' if kind == 'h' else 'k_top']].assign(season=s.season + 1)
    if kind == 'h':
        F['contact'] = pc.contact <= 25
        F['discipline'] = pc.discipline <= 25
        F['power'] = (pc.power <= 25) & ~s.pos.isin(['C', 'MI'])
        pr = s[['player_id', 'season']].merge(prev, on=['player_id', 'season'], how='left')
        same = (pr.lvl.to_numpy() == s.lvl.to_numpy())
        F['power_drop'] = same & (pr.n_top.to_numpy() >= 200) & (n >= 200) & (s.iso_top < pr.iso_top.to_numpy() - 15)
        F['babip'] = (pc.babip >= 90) & (n >= 150)
        F['speed'] = (pc.speed >= 80) & (n >= 150)
        F['promote'] = (pc.production >= 80) & (n >= 200)
    else:
        F['command'] = pc.control <= 25
        F['bats'] = pc.strikeouts <= 25
        F['hr'] = (pc.hr <= 20) & (n >= 150)
        F['luck'] = ((s.era_raw - s.fip_raw) >= 1.5) & (n >= 150)
        F['innings'] = (s.gs_share >= 0.6) & (s.ip < 80) & (s.lvl >= 2)
        F['promote'] = (pc.kbb >= 80) & (n >= 200)
    F['old'] = (s.age_rel >= 2) & (n >= 150)
    F['young'] = (s.age_rel <= -2) & (n >= 150)
    F['small'] = n < 100
    return F.fillna(False).astype(int)


def validate(s, pc, kind, tier, agebin):
    """Does each flag go with what it claims, in later seasons? Every test compares flagged players with
    unflagged players at the same level, age for level and production tier (unless the flag is about one of those)."""
    rng = np.random.default_rng(RNG_SEED)
    F = flag_frame(s, pc, kind)
    base = ~s.veteran & ~s.censored & (s.season != 2019)
    df = pd.DataFrame(dict(player_id=s.player_id, lvl=s.lvl, ab=agebin, tier=tier, season=s.season))
    for c in F:
        df['f_' + c] = F[c]
    # outcomes
    m2 = B.cohort(s, 'mlb2') & s.avail_mlb2
    df['mlb2'] = s.y_mlb2.where(m2)
    nxt = B.cohort(s, 'next') & s.avail_next
    df['moved_up'] = s.y_next.where(nxt)
    df['exit'] = s.exit.where(s.c_exit)
    nn = s[['player_id', 'season', 'n_top'] + [c for c in ('k_raw', 'bb_raw', 'iso_raw', 'babip_raw', 'hr_raw', 'era_raw', 'fip_raw') if c in s]].assign(season=s.season - 1)
    nx = s[['player_id', 'season']].merge(nn, on=['player_id', 'season'], how='left', suffixes=('', '_n'))
    plays = (nx.n_top.to_numpy() >= 150) & (s.n_top.to_numpy() >= 150)
    pcn = pc.copy(); pcn['player_id'] = s.player_id; pcn['season'] = s.season - 1
    pcx = s[['player_id', 'season']].merge(pcn, on=['player_id', 'season'], how='left')
    if kind == 'h':
        df['babip_change'] = np.where(plays, nx.babip_raw.to_numpy() - s.babip_raw.to_numpy(), np.nan)
        df['still_contact'] = np.where(plays, (pcx.contact.to_numpy() <= 25).astype(float), np.nan)
        df['still_discipline'] = np.where(plays, (pcx.discipline.to_numpy() <= 25).astype(float), np.nan)
        df['still_power'] = np.where(plays, (pcx.power.to_numpy() <= 25).astype(float), np.nan)
        df['still_speed'] = np.where(plays, (pcx.speed.to_numpy() >= 60).astype(float), np.nan)
    else:
        df['hr_change'] = np.where(plays, nx.hr_raw.to_numpy() - s.hr_raw.to_numpy(), np.nan)
        df['era_change'] = np.where(plays, nx.era_raw.to_numpy() - s.era_raw.to_numpy(), np.nan)
        df['still_command'] = np.where(plays, (pcx.control.to_numpy() <= 25).astype(float), np.nan)
        df['still_bats'] = np.where(plays, (pcx.strikeouts.to_numpy() <= 25).astype(float), np.nan)
    df['abs_change'] = np.where(plays | ((s.n_top.to_numpy() < 100) & (nx.n_top.to_numpy() >= 150)), np.abs(s.pv_n.to_numpy() - s.pv.to_numpy()), np.nan)
    df = df[base.to_numpy()]
    full = ['lvl', 'ab', 'tier']
    tests = dict(h=[('contact', 'mlb2', -1, full, 'reached MLB within two seasons'), ('contact', 'still_contact', 1, full, 'still in the bottom quarter for contact the next season'),
                    ('discipline', 'mlb2', -1, full, 'reached MLB within two seasons'), ('discipline', 'still_discipline', 1, full, 'still in the bottom quarter for walks the next season'),
                    ('power', 'mlb2', -1, full, 'reached MLB within two seasons'), ('power', 'still_power', 1, full, 'still in the bottom quarter for power the next season'),
                    ('power_drop', 'mlb2', -1, full, 'reached MLB within two seasons'),
                    ('babip', 'babip_change', -1, full, 'change in average on balls in play the next season'),
                    ('speed', 'still_speed', 1, full, 'still in the top 40% for steal attempts the next season'),
                    ('promote', 'moved_up', 1, ['lvl', 'ab'], 'played at a higher level the next season')],
                 p=[('command', 'mlb2', -1, full, 'reached MLB within two seasons'), ('command', 'still_command', 1, full, 'still in the bottom quarter for control the next season'),
                    ('bats', 'mlb2', -1, full, 'reached MLB within two seasons'), ('bats', 'still_bats', 1, full, 'still in the bottom quarter for strikeouts the next season'),
                    ('hr', 'hr_change', -1, full, 'change in home runs per batter faced the next season'),
                    ('luck', 'era_change', -1, full, 'change in ERA the next season'),
                    ('innings', 'exit', 1, ['lvl', 'ab'], 'no recorded appearance the next season'),
                    ('promote', 'moved_up', 1, ['lvl', 'ab'], 'played at a higher level the next season')])[kind]
    tests += [('old', 'mlb2', -1, ['lvl', 'tier'], 'reached MLB within two seasons'), ('young', 'mlb2', 1, ['lvl', 'tier'], 'reached MLB within two seasons'),
              ('small', 'abs_change', 1, ['lvl', 'ab'], 'size of the change in production the next season')]
    out = []
    for flag, y, exp, strata, label in tests:
        r = _strat_diff(df, 'f_' + flag, y, strata, exp, rng)
        if r is None:
            continue
        early = _strat_diff(df[df.season <= 2016], 'f_' + flag, y, strata, exp, rng, reps=300)
        late = _strat_diff(df[df.season >= 2021], 'f_' + flag, y, strata, exp, rng, reps=300)
        r.update(code=flag, outcome=y, label=label, strata=strata,
                 early=None if early is None else dict(diff=early['diff'], lo=early['lo'], hi=early['hi'], n=early['n']),
                 late=None if late is None else dict(diff=late['diff'], lo=late['lo'], hi=late['hi'], n=late['n']))
        out.append(r)
    return out


def validate_benchmarks(s, pc, kind, tier, agebin):
    """Players below the 60th percentile on a measure who reached it the next season, against those who did not:
    did they reach MLB within two seasons of that next season more often? Same level, age for level and tier."""
    rng = np.random.default_rng(RNG_SEED + 1)
    keymap = dict(h=dict(k='contact', bb='discipline', iso='power'), p=dict(k='strikeouts', bb='control', hr='hr'))[kind]
    t = pd.DataFrame(dict(player_id=s.player_id, season=s.season, lvl=s.lvl, n=s.n_top, ab=agebin, tier=tier, vet=s.veteran, cen=s.censored))
    for m, pk in keymap.items():
        t['pc_' + m] = pc[pk]
    nxt = s[['player_id', 'season', 'n_top', 'y_mlb2', 'avail_mlb2', 'mlb_any', 'mlb_seasons_before']].copy()
    for m, pk in keymap.items():
        nxt['pc_' + m] = pc[pk]
    nxt['ok'] = nxt.avail_mlb2 & ~nxt.mlb_any & (nxt.mlb_seasons_before == 0)
    nxt = nxt.assign(season=nxt.season - 1)
    p = t.merge(nxt, on=['player_id', 'season'], suffixes=('', '_n'))
    p = p[(p.n >= 150) & (p.n_top >= 150) & ~p.vet & ~p.cen & p.ok & (p.season != 2019)]
    out = []
    for m in keymap:
        g = p[p['pc_' + m] < BENCH_PCT].copy()
        g['reached'] = (g['pc_' + m + '_n'] >= BENCH_PCT).astype(int)
        r = _strat_diff(g, 'reached', 'y_mlb2', ['lvl', 'ab', 'tier'], 1, rng)
        if r:
            r.update(metric=m)
            out.append(r)
    return out


# ----------------------------------------------------------------------------- depth charts
def mlb_depth(raw_h, raw_p, mh, mp, season=B.CURRENT):
    """2026 MLB players by club and position, with playing time and production against the MLB average."""
    by_name = {v: k for k, v in B.ORG_NAMES.items()}
    h = mh[(mh.season == season) & (mh.position != 'P') & (mh.plateAppearances > 0)].copy()
    lg_ops = float(((h.hits + h.baseOnBalls + h.hitByPitch.fillna(0)).sum() / (h.atBats + h.baseOnBalls + h.hitByPitch.fillna(0) + h.sacFlies.fillna(0)).sum())
                   + h.totalBases.sum() / h.atBats.sum())
    h['opsx'] = 100 * (h.obp + h.slg) / lg_ops
    h['pg'] = h.position.map(B.pos_group)
    # OPS against the MLB average at the same position group, weighted by plate appearances
    pos_ops = {g: float((x.plateAppearances * (x.obp + x.slg)).sum() / x.plateAppearances.sum()) for g, x in h.groupby('pg')}
    h['opsx_pos'] = 100 * (h.obp + h.slg) / h.pg.map(pos_ops)
    p = mp[(mp.season == season) & (mp.battersFaced > 0)].copy()
    lg = p[['strikeOuts', 'baseOnBalls', 'battersFaced', 'earnedRuns', 'outs']].sum()
    lg_era = 9 * lg.earnedRuns / (lg.outs / 3)
    hit = [[by_name.get(r.reported_team_name), int(r.player_id), r.player_name, r.pg, int(r.age) if pd.notna(r.age) else None,
            int(r.plateAppearances), int(round(r.opsx_pos)) if pd.notna(r.opsx_pos) else None, int(r.numTeams > 1), int(round(r.opsx)) if pd.notna(r.opsx) else None]
           for r in h.itertuples() if by_name.get(r.reported_team_name)]
    pit = [[by_name.get(r.reported_team_name), int(r.player_id), r.player_name, 'SP' if (r.gamesStarted / max(1, r.gamesPitched)) >= 0.5 else 'RP',
            int(r.age) if pd.notna(r.age) else None, round(float(r.outs / 3), 1), round(float(r.era), 2) if pd.notna(r.era) and np.isfinite(r.era) else None,
            round(float(100 * (r.strikeOuts - r.baseOnBalls) / r.battersFaced), 1), int(r.numTeams > 1)]
           for r in p.itertuples() if by_name.get(r.reported_team_name)]
    unmatched = sorted(set(h.reported_team_name) - set(by_name)) + sorted(set(p.reported_team_name) - set(by_name))
    return dict(hitters=hit, pitchers=pit, lg_ops=round(lg_ops, 4), pos_ops={k: round(v, 4) for k, v in pos_ops.items()}, lg_era=round(float(lg_era), 2), unmatched=unmatched)
