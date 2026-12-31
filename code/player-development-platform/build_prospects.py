"""Player Development 3.4: minor league development and promotion readiness.

    python build_prospects.py            # builds data/prospects/* and public/prospect-lab.html

Input: the MLB Stats API season leaderboards in data/milb (2006-2026, MiLB and MLB, hitting and
pitching), checked against data/milb/MANIFEST.json. Everything here is season-level: one row per
player, season and level. There are no game logs, transactions or scouting grades.
"""
import gzip
import hashlib
import json
import math
import re
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent
MILB = ROOT / 'data' / 'milb'
OUT = ROOT / 'data' / 'prospects'
SEED = 34
CURRENT = 2026
MEX = 125                     # Mexican League, historically classified as Triple-A by the API
RANK = {16: 0, 15: 1, 14: 2, 13: 3, 12: 4, 11: 5, 1: 6}
LEVEL = {0: 'Rookie', 1: 'Short-season A', 2: 'Single-A', 3: 'High-A', 4: 'Double-A', 5: 'Triple-A', 6: 'MLB'}
SHORT = {0: 'Rk', 1: 'A-', 2: 'A', 3: 'A+', 4: 'AA', 5: 'AAA', 6: 'MLB'}
ROOKIE_AB, ROOKIE_OUTS = 130, 150          # MLB rookie limits: 130 at-bats or 50 innings
ORGS = {  # 2026 parent clubs and the words their complex-league teams use
    'ARI': ['D-backs', 'Arizona'], 'ATL': ['Braves'], 'BAL': ['Orioles'], 'BOS': ['Red Sox'], 'CHC': ['Cubs'],
    'CWS': ['White Sox'], 'CIN': ['Reds', 'Rojos'], 'CLE': ['Guardians', 'CLE'], 'COL': ['Rockies', 'Colorado'],
    'DET': ['Tigers'], 'HOU': ['Astros'], 'KC': ['Royals'], 'LAA': ['Angels'], 'LAD': ['Dodgers', 'LAD'],
    'MIA': ['Marlins', 'Miami'], 'MIL': ['Brewers'], 'MIN': ['Twins'], 'NYM': ['Mets'], 'NYY': ['Yankees', 'NYY'],
    'ATH': ['Athletics'], 'PHI': ['Phillies'], 'PIT': ['Pirates'], 'SD': ['Padres'], 'SF': ['Giants'],
    'SEA': ['Mariners'], 'STL': ['Cardinals'], 'TB': ['Rays', 'Tampa Bay'], 'TEX': ['Rangers'],
    'TOR': ['Blue Jays'], 'WSH': ['Nationals'],
}
ORG_NAMES = {'ARI': 'Arizona Diamondbacks', 'ATL': 'Atlanta Braves', 'BAL': 'Baltimore Orioles', 'BOS': 'Boston Red Sox',
             'CHC': 'Chicago Cubs', 'CWS': 'Chicago White Sox', 'CIN': 'Cincinnati Reds', 'CLE': 'Cleveland Guardians',
             'COL': 'Colorado Rockies', 'DET': 'Detroit Tigers', 'HOU': 'Houston Astros', 'KC': 'Kansas City Royals',
             'LAA': 'Los Angeles Angels', 'LAD': 'Los Angeles Dodgers', 'MIA': 'Miami Marlins', 'MIL': 'Milwaukee Brewers',
             'MIN': 'Minnesota Twins', 'NYM': 'New York Mets', 'NYY': 'New York Yankees', 'ATH': 'Athletics',
             'PHI': 'Philadelphia Phillies', 'PIT': 'Pittsburgh Pirates', 'SD': 'San Diego Padres', 'SF': 'San Francisco Giants',
             'SEA': 'Seattle Mariners', 'STL': 'St. Louis Cardinals', 'TB': 'Tampa Bay Rays', 'TEX': 'Texas Rangers',
             'TOR': 'Toronto Blue Jays', 'WSH': 'Washington Nationals'}
NUM_H = ['age', 'gamesPlayed', 'plateAppearances', 'atBats', 'hits', 'doubles', 'triples', 'homeRuns', 'baseOnBalls',
         'intentionalWalks', 'hitByPitch', 'strikeOuts', 'sacFlies', 'sacBunts', 'stolenBases', 'caughtStealing',
         'groundOuts', 'airOuts', 'totalBases', 'runs', 'rbi']
NUM_P = ['age', 'gamesPitched', 'gamesStarted', 'outs', 'battersFaced', 'hits', 'homeRuns', 'baseOnBalls', 'intentionalWalks',
         'hitBatsmen', 'strikeOuts', 'earnedRuns', 'runs', 'groundOuts', 'airOuts', 'numberOfPitches', 'strikes', 'saves', 'holds']


def sha256(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 20), b''):
            h.update(chunk)
    return h.hexdigest()


def read(name):
    return pd.read_csv(MILB / f'{name}_2006-2026.csv.gz', encoding='utf-8-sig', low_memory=False)


def load():
    """The four source files with the API's rate strings dropped and counts made numeric."""
    man = json.loads((MILB / 'MANIFEST.json').read_text())
    raw = {}
    for f, m in man['files'].items():
        path = MILB / (f + '.gz')
        with gzip.open(path, 'rb') as raw_csv:
            if hashlib.file_digest(raw_csv, 'sha256').hexdigest() != m['sha256']:
                raise ValueError(f'{f}: source checksum differs from MANIFEST.json')
        d = pd.read_csv(path, encoding='utf-8-sig', low_memory=False)
        if len(d) != m['rows']:
            raise SystemExit(f'{f}: {len(d)} rows, manifest says {m["rows"]}')
        raw[f.split('_2006')[0]] = d
    out = {}
    for key, cols in (('MiLB_hitting', NUM_H), ('MiLB_pitching', NUM_P), ('MLB_hitting', NUM_H), ('MLB_pitching', NUM_P)):
        d = raw[key].copy()
        for c in cols:
            d[c] = pd.to_numeric(d[c], errors='coerce')
        d['lvl'] = d.sport_id.map(RANK)
        out[key] = d
    return out


def participation(src):
    """Index recorded appearances before role, sample-size and performance filters.

    Season leaderboards have no roster history. A game counts even with zero PA/BF.
    Deduplicate both roles by MLBAM ID and season, retaining the highest minor
    level separately so an MLB appearance can take precedence in historical paths.
    """
    minor, majors = {}, set()
    for league in ('MiLB', 'MLB'):
        for role, games, volume in (('hitting', 'gamesPlayed', 'plateAppearances'),
                                    ('pitching', 'gamesPitched', 'battersFaced')):
            d = src[f'{league}_{role}']
            valid = d.player_id.gt(0) & d.season.notna() & d.lvl.notna() & d.reported_league_id.ne(MEX)
            played = d[games].gt(0) | d[volume].gt(0)
            rows = d.loc[valid & played, ['player_id', 'season', 'lvl']]
            for pid, year, level in rows.itertuples(index=False, name=None):
                key = (int(pid), int(year))
                if league == 'MLB':
                    majors.add(key)
                else:
                    minor[key] = max(minor.get(key, -1), int(level))
    return set(minor) | majors, minor, majors


def clean(src):
    """Rows usable for player development work, with the reason each other row was set aside."""
    log = []
    res = {}
    for key in ('MiLB_hitting', 'MiLB_pitching'):
        d = src[key]
        n0 = len(d)
        bad_id = (d.player_id <= 0) | d.player_name.isna()
        mex = d.reported_league_id == MEX
        empty = (d.plateAppearances.fillna(0) == 0) if 'hitting' in key else (d.battersFaced.fillna(0) == 0)
        pitch_bat = (d.position == 'P') if 'hitting' in key else pd.Series(False, index=d.index)
        # Position players used in mop-up innings. Two-way players and conversions with 50 or more
        # batters faced at a level stay in.
        pos_pitch = (~d.position.isin(['P', 'TWP']) & (d.battersFaced.fillna(0) < 50)) if 'pitching' in key else pd.Series(False, index=d.index)
        keep = ~(bad_id | mex | empty | pitch_bat | pos_pitch)
        log.append(dict(file=key, rows=n0, unidentified=int(bad_id.sum()), mexican_league=int((mex & ~bad_id).sum()),
                        no_plate_appearances=int((empty & ~bad_id & ~mex).sum()), pitchers_batting=int((pitch_bat & ~bad_id & ~mex & ~empty).sum()),
                        position_players_pitching=int((pos_pitch & ~bad_id & ~mex & ~empty).sum()),
                        kept=int(keep.sum())))
        res[key] = d[keep].copy()
    for key in ('MLB_hitting', 'MLB_pitching'):
        res[key] = src[key][src[key].player_id > 0].copy()
    return res, log


# ----------------------------------------------------------------------------- organizations
def org_from_name(name):
    for org, words in sorted(ORGS.items(), key=lambda kv: -max(len(w) for w in kv[1])):
        for w in words:
            if re.search(rf'(^|\s){re.escape(w)}(\s|$)', name):
                return org
    return None


PARENT_MLB_ID = {'LAA': 108, 'ARI': 109, 'BAL': 110, 'BOS': 111, 'CHC': 112, 'CIN': 113, 'CLE': 114, 'COL': 115, 'DET': 116, 'HOU': 117,
                 'KC': 118, 'LAD': 119, 'WSH': 120, 'NYM': 121, 'ATH': 133, 'PIT': 134, 'SD': 135, 'SEA': 136, 'SF': 137, 'STL': 138,
                 'TB': 139, 'TEX': 140, 'TOR': 141, 'MIN': 142, 'PHI': 143, 'ATL': 144, 'CWS': 145, 'MIA': 146, 'NYY': 147, 'MIL': 158}
AFFIL = MILB / 'affiliates'
FULL_LEVELS = ('Triple-A', 'Double-A', 'High-A', 'Single-A')


def verified_affiliates(teams):
    """Parent club of every 2026 full-season team from MLB.com's affiliate list.

    The list (read Dec. 30, 2026) already uses three names that take effect in 2027. Those three
    are matched through renames_2027.csv, which gives the source for each rename. Complex-league
    and DSL teams are not on the list and carry the club's name, so they are assigned by name.
    Every full-season team must be found exactly once, at the level the source data give it.
    """
    lines = [l for l in (AFFIL / 'mlb_com_by_affiliate_2026-12-30.txt').read_text().splitlines() if l.strip() and not l.startswith('#')]
    by_name = {v: k for k, v in ORG_NAMES.items()}
    listed = {}
    for l in lines:
        club, *names = [x.strip() for x in l.split('|')]
        for lv, nm in zip(FULL_LEVELS, names):
            listed[nm] = (by_name[club], lv)
    ren = pd.read_csv(AFFIL / 'renames_2027.csv')
    alias = dict(zip(ren.team_2026, ren.name_on_mlb_com))
    src = dict(zip(ren.team_2026, ren.source_url))
    out, rows = {}, []
    for t in teams:
        if t['level'] not in FULL_LEVELS:
            named = org_from_name(t['team'])
            if named is None:
                raise SystemExit(f"no club for {t['team']}")
            out[t['team_id']] = named
            rows.append(dict(t, verified=named, method='team name', parent_mlb_id=PARENT_MLB_ID[named], agrees=named == t['org']))
            continue
        nm = t['team'] if t['team'] in listed else alias.get(t['team'])
        if nm not in listed:
            raise SystemExit(f"{t['team']} is not on the MLB.com affiliate list")
        club, lv = listed[nm]
        if lv != t['level']:
            raise SystemExit(f"{t['team']}: MLB.com lists it at {lv}, the data at {t['level']}")
        out[t['team_id']] = club
        rows.append(dict(t, verified=club, method='MLB.com list' if nm == t['team'] else 'MLB.com list, 2027 name ' + nm,
                         source=src.get(t['team'], 'https://mlb.com/milb/about/teams/by-affiliate'), parent_mlb_id=PARENT_MLB_ID[club], agrees=club == t['org']))
    used = [r for r in rows if r['level'] in FULL_LEVELS]
    if len(used) != len(listed) or len({r['team_id'] for r in used}) != len(listed):
        raise SystemExit('the MLB.com list and the 2026 teams do not line up one to one')
    return out, rows


def infer_orgs(h, p, season=CURRENT):
    """Parent club of each 2026 affiliate.

    Complex-league and DSL teams carry the parent's name. Each full-season affiliate is linked to
    them by players who played for both in 2026, and each level's 30 teams are matched one-to-one
    to the 30 clubs. Names that include a club's nickname are held back as a check.
    """
    from scipy.optimize import linear_sum_assignment
    rows = pd.concat([h[['player_id', 'season', 'lvl', 'reported_team_id', 'reported_team_name', 'numTeams']],
                      p[['player_id', 'season', 'lvl', 'reported_team_id', 'reported_team_name', 'numTeams']]])
    rows = rows[(rows.season == season) & (rows.lvl < 6)]
    teams = rows.drop_duplicates('reported_team_id').set_index('reported_team_id')[['reported_team_name', 'lvl']]
    single = rows[rows.numTeams == 1].drop_duplicates(['player_id', 'reported_team_id'])
    pairs = single.merge(single, on='player_id')
    pairs = pairs[pairs.reported_team_id_x != pairs.reported_team_id_y]
    w = pairs.groupby(['reported_team_id_x', 'reported_team_id_y']).size()
    org = {t: org_from_name(n) for t, n in teams.reported_team_name.items() if teams.loc[t, 'lvl'] == 0}
    orgs = sorted(ORGS)
    full = teams[teams['lvl'] > 0]
    margin = {}
    for _ in range(3):
        new = {}
        for lv, grp in full.groupby('lvl'):
            ids = list(grp.index)
            score = np.zeros((len(ids), len(orgs)))
            for i, t in enumerate(ids):
                if t in w.index.get_level_values(0):
                    for other, n in w.loc[t].items():
                        o = org.get(other)
                        if o:
                            score[i, orgs.index(o)] += n
            r, c = linear_sum_assignment(-score)
            for i, j in zip(r, c):
                new[ids[i]] = orgs[j]
                srt = np.sort(score[i])[::-1]
                margin[ids[i]] = (int(score[i, j]), int(srt[1]) if score[i, j] == srt[0] else int(srt[0]))
        org.update(new)
    check = []
    for t, name in full.reported_team_name.items():
        named = org_from_name(name)
        if named:
            check.append(dict(team=name, named=named, inferred=org[t], passed=named == org[t]))
    table = [dict(team_id=int(t), team=teams.loc[t, 'reported_team_name'], level=LEVEL[int(teams.loc[t, 'lvl'])], org=org.get(t),
                  links=margin.get(t, (None, None))[0], next_best=margin.get(t, (None, None))[1]) for t in teams.index]
    per_level = pd.DataFrame(table)
    complete = bool(all(per_level[per_level.level == LEVEL[lv]].org.nunique() == 30 for lv in range(2, 6)))
    return {int(k): v for k, v in org.items()}, dict(teams=table, name_check=check, one_per_level=complete)


# ----------------------------------------------------------------------------- rates and league context
def hit_rates(d):
    pa = d.plateAppearances
    singles = d.hits - d.doubles - d.triples - d.homeRuns
    d['k'] = d.strikeOuts / pa
    d['bb'] = d.baseOnBalls / pa
    d['iso'] = (d.totalBases - d.hits) / d.atBats.where(d.atBats > 0)
    bip = d.atBats - d.strikeOuts - d.homeRuns + d.sacFlies.fillna(0)
    d['babip'] = (d.hits - d.homeRuns) / bip.where(bip > 0)
    d['obp'] = (d.hits + d.baseOnBalls + d.hitByPitch.fillna(0)) / (d.atBats + d.baseOnBalls + d.hitByPitch.fillna(0) + d.sacFlies.fillna(0)).where(pa > 0)
    d['slg'] = d.totalBases / d.atBats.where(d.atBats > 0)
    d['hr'] = d.homeRuns / pa
    d['sba'] = (d.stolenBases.fillna(0) + d.caughtStealing.fillna(0)) / (singles + d.baseOnBalls + d.hitByPitch.fillna(0)).where(singles + d.baseOnBalls > 0)
    d['n'] = pa
    return d


def pit_rates(d):
    bf, ip = d.battersFaced, d.outs / 3
    d['k'] = d.strikeOuts / bf
    d['bb'] = d.baseOnBalls / bf
    d['kbb'] = d.k - d.bb
    d['hr'] = d.homeRuns / bf
    go_ao = d.groundOuts + d.airOuts
    d['gb'] = d.groundOuts / go_ao.where(go_ao > 0)
    d['era'] = 9 * d.earnedRuns / ip.where(ip > 0)
    d['fip_raw'] = (13 * d.homeRuns + 3 * (d.baseOnBalls + d.hitBatsmen.fillna(0)) - 2 * d.strikeOuts) / ip.where(ip > 0)
    if 'gamesStarted' in d:
        d['gs_share'] = d.gamesStarted / d.gamesPitched.where(d.gamesPitched > 0)
    d['ip'] = ip
    d['n'] = bf
    return d


SUMS_H = ['plateAppearances', 'atBats', 'hits', 'doubles', 'triples', 'homeRuns', 'baseOnBalls', 'hitByPitch', 'strikeOuts',
          'sacFlies', 'totalBases', 'stolenBases', 'caughtStealing']
SUMS_P = ['battersFaced', 'outs', 'hits', 'homeRuns', 'baseOnBalls', 'hitBatsmen', 'strikeOuts', 'earnedRuns', 'groundOuts', 'airOuts']


def level_table(d, lv, kind):
    """League rates for each level and season (all leagues at the level together), for reference lines on the page."""
    g = d.groupby(['season', 'lvl'])[SUMS_H if kind == 'h' else SUMS_P].sum().reset_index()
    g = (hit_rates(g) if kind == 'h' else pit_rates(g)).merge(lv, on=['season', 'lvl'])
    cols = ['k', 'bb', 'iso', 'babip', 'obp', 'slg'] if kind == 'h' else ['k', 'bb', 'hr', 'gb']
    out = [[int(r.season), int(r.lvl)] + [int(round(1000 * getattr(r, c))) for c in cols] + ([int(round(100 * r.era))] if kind == 'p' else []) + [int(round(10 * r.age_mean))]
           for r in g.itertuples()]
    return out


def context(d, kind):
    """League-season rates (per league within a level) and level-season age, weighted by plate appearances or batters faced."""
    sums = SUMS_H if kind == 'h' else SUMS_P
    lg = d.groupby(['season', 'lvl', 'reported_league_id'])[sums].sum().reset_index()
    lg = hit_rates(lg) if kind == 'h' else pit_rates(lg)
    if kind == 'p':
        lg['fip_c'] = lg.era - lg.fip_raw
    w = d.n
    age = d.assign(wa=d.age * w, wa2=d.age ** 2 * w, w=w).groupby(['season', 'lvl'])[['wa', 'wa2', 'w']].sum()
    lv = pd.DataFrame(dict(age_mean=age.wa / age.w, age_sd=np.sqrt(age.wa2 / age.w - (age.wa / age.w) ** 2))).reset_index()
    return lg, lv


STATS_H = ['k', 'bb', 'iso', 'babip', 'obp', 'slg', 'hr', 'sba']
STATS_P = ['k', 'bb', 'kbb', 'hr', 'gb', 'era', 'fip']


def add_context(d, lg, lv, kind):
    stats = STATS_H if kind == 'h' else STATS_P
    cols = [s for s in stats if s != 'fip'] + (['fip_c'] if kind == 'p' else [])
    m = lg[['season', 'lvl', 'reported_league_id'] + cols].rename(columns={s: 'lg_' + s for s in cols})
    d = d.merge(m, on=['season', 'lvl', 'reported_league_id'], how='left').merge(lv, on=['season', 'lvl'], how='left')
    if kind == 'p':
        d['fip'] = d.fip_raw + d.lg_fip_c
        d['lg_fip'] = d.lg_era          # by construction league FIP equals league ERA
    d['age_rel'] = d.age - d.age_mean
    for s in stats:
        d[s + '_i'] = 100 * d[s] / d['lg_' + s]
    if kind == 'h':
        d['ops'] = d.obp + d.slg
        d['ops_i'] = 100 * (d.obp / d.lg_obp + d.slg / d.lg_slg - 1)     # OPS+ style, before park adjustment
    return d


# ----------------------------------------------------------------------------- reliability and player-seasons
IDX_H = ['k', 'bb', 'iso', 'babip', 'ops', 'sba']
IDX_P = ['k', 'bb', 'hr', 'gb', 'fip', 'era']


def reliability(d, kind, last=None):
    """How many plate appearances (or batters faced) it takes before a rate means as much as the league average.

    From players with consecutive seasons at the same level and 200-600 PA or BF in both: with
    year-to-year correlation r at a typical sample n, the constant is n(1 - r) / r. Real change
    between seasons lowers r, so these constants lean conservative. With `last`, only pairs whose
    two seasons both fall on or before that season are used, so the model's test seasons play no
    part in the constants.
    """
    stats = IDX_H if kind == 'h' else IDX_P
    x = d[(d.n >= 200) & (d.n <= 600) & (d.numTeams == 1)][['player_id', 'season', 'lvl', 'n'] + [s + '_i' for s in stats]]
    if last is not None:
        x = x[x.season <= last]
    y = x.assign(season=x.season - 1)
    m = x.merge(y, on=['player_id', 'season', 'lvl'], suffixes=('', '_next'))
    out = {}
    for s in stats:
        a, b = m[s + '_i'], m[s + '_i_next']
        ok = a.notna() & b.notna() & np.isfinite(a) & np.isfinite(b)
        r = float(np.corrcoef(a[ok], b[ok])[0, 1])
        nbar = float(m.loc[ok, ['n', 'n_next']].mean().mean())
        out[s] = dict(r=round(r, 3), pairs=int(ok.sum()), typical_n=round(nbar), k0=round(nbar * (1 - r) / r))
    return out


def shrink(d, rel, kind):
    for s in (IDX_H if kind == 'h' else IDX_P):
        k0 = rel[s]['k0']
        v = d[s + '_i'].where(np.isfinite(d[s + '_i']))
        d[s + '_s'] = (d.n * v.fillna(100) + k0 * 100) / (d.n + k0)
    return d


def pos_group(p):
    return {'C': 'C', 'SS': 'MI', '2B': 'MI', '3B': 'CI', '1B': 'CI', 'LF': 'OF', 'CF': 'OF', 'RF': 'OF', 'DH': 'DH'}.get(p, 'UT')


def player_seasons(d, mlb_h, mlb_p, kind):
    """One row per player and season: the highest level reached, how he did there and overall, and his MLB history."""
    stats = IDX_H if kind == 'h' else IDX_P
    d = d.sort_values(['player_id', 'season', 'lvl'])
    top = d.loc[d.groupby(['player_id', 'season']).lvl.idxmax()].set_index(['player_id', 'season'])
    g = d.groupby(['player_id', 'season'])
    s = pd.DataFrame(dict(lvl=top.lvl, lvl_min=g.lvl.min(), levels=g.lvl.nunique(), n_top=top.n, n_all=g.n.sum(),
                          age=top.age, age_rel=top.age_rel, name=top.player_name, team_id=top.reported_team_id,
                          team=top.reported_team_name, multi=top.numTeams > 1))
    raw = ['k', 'bb', 'iso', 'babip', 'obp', 'slg', 'hr', 'sba', 'ops_i'] if kind == 'h' else ['k', 'bb', 'kbb', 'hr', 'gb', 'era', 'fip']
    for st in raw:
        s[st + '_raw'] = top[st]
    for st in stats:
        s[st + '_top'] = top[st + '_s']
        w = d.assign(_w=d.n * d[st + '_s'])
        s[st + '_all'] = w.groupby(['player_id', 'season'])._w.sum() / g.n.sum()
    if kind == 'h':
        s['pos'] = top.position.map(pos_group)
        s['ops_raw'] = top.ops
    else:
        s['gs_share'] = (g.gamesStarted.sum() / g.gamesPitched.sum()).clip(0, 1)
        s['ip'] = g.ip.sum()
    s = s.reset_index()
    # MLB history in the window. Rookie status: under 130 MLB at-bats and 50 innings before the season.
    mh = mlb_h.groupby(['player_id', 'season']).agg(mlb_pa=('plateAppearances', 'sum'), mlb_ab=('atBats', 'sum')).reset_index()
    mp = mlb_p.groupby(['player_id', 'season']).agg(mlb_bf=('battersFaced', 'sum'), mlb_outs=('outs', 'sum')).reset_index()
    mlb = mh.merge(mp, on=['player_id', 'season'], how='outer').fillna(0)
    mlb['mlb_any'] = (mlb.mlb_pa > 0) | (mlb.mlb_bf > 0)
    s = s.merge(mlb, on=['player_id', 'season'], how='left')
    for c in ('mlb_pa', 'mlb_ab', 'mlb_bf', 'mlb_outs'):
        s[c] = s[c].fillna(0)
    s['mlb_any'] = s.mlb_any.fillna(False).astype(bool)
    cum = mlb.sort_values('season').groupby('player_id')
    mlb = mlb.assign(cum_ab=cum.mlb_ab.cumsum() - mlb.mlb_ab, cum_outs=cum.mlb_outs.cumsum() - mlb.mlb_outs,
                     cum_any=cum.mlb_any.cumsum() - mlb.mlb_any.astype(int))
    first_mlb = mlb[mlb.mlb_any].groupby('player_id').season.min()
    s['first_mlb'] = s.player_id.map(first_mlb)
    # MLB at-bats and outs before this season
    before = []
    mlb_by = {k: v.sort_values('season') for k, v in mlb.groupby('player_id')}
    for pid, season in zip(s.player_id, s.season):
        m = mlb_by.get(pid)
        if m is None:
            before.append((0.0, 0.0, 0))
        else:
            b = m[m.season < season]
            before.append((float(b.mlb_ab.sum()), float(b.mlb_outs.sum()), int(b.mlb_any.sum())))
    s[['ab_before', 'outs_before', 'mlb_seasons_before']] = before
    s['veteran'] = (s.ab_before >= ROOKIE_AB) | (s.outs_before >= ROOKIE_OUTS)
    first = pd.concat([d[['player_id', 'season', 'age']], mlb_h[['player_id', 'season', 'age']], mlb_p[['player_id', 'season', 'age']]])
    f = first.sort_values('season').groupby('player_id').first()
    s['first_seen'] = s.player_id.map(f.season)
    # A player whose implied age in 2006 was 23 or more may have pro or MLB history before the data starts
    # (including veterans returning from Japan or independent ball), so his early record is incomplete.
    s['censored'] = (s.player_id.map(f.age) - (s.first_seen - 2006)) >= 23
    s['pro_years'] = s.season - s.first_seen
    prev = s[['player_id', 'season', 'lvl']].assign(season=s.season + 1).rename(columns={'lvl': 'lvl_prev'})
    s = s.merge(prev, on=['player_id', 'season'], how='left')
    s['up_in_season'] = (s.lvl > s.lvl_min).astype(int)
    s['step'] = (s.lvl - s.lvl_prev).fillna(0)
    s['new'] = s.lvl_prev.isna().astype(int)
    return s, mlb


def outcomes(s, mlb, kind):
    """Did he reach a higher level the next season, MLB within two seasons, and sustained MLB time within three?

    The next season after 2019 is 2021 for minor league levels because 2020 had no minor league
    season. Snapshots from 2019 are left out of fitting and testing for that reason.
    """
    lvl_of = dict(zip(zip(s.player_id, s.season), s.lvl))
    any_of = {k: bool(v) for k, v in zip(zip(mlb.player_id, mlb.season), mlb.mlb_any)}
    vol = 'mlb_pa' if kind == 'h' else 'mlb_outs'
    vol_of = dict(zip(zip(mlb.player_id, mlb.season), mlb[vol]))
    nxt, two, three = [], [], []
    for pid, y, lv in zip(s.player_id, s.season, s.lvl):
        ln = 6 if any_of.get((pid, y + 1)) else lvl_of.get((pid, y + 1), -1)
        nxt.append(1 if ln > lv else 0)
        two.append(1 if (any_of.get((pid, y + 1)) or any_of.get((pid, y + 2))) else 0)
        three.append(sum(vol_of.get((pid, y + k), 0.0) for k in (1, 2, 3)))
    s['y_next'] = nxt
    s['y_mlb2'] = two
    s['mlb_vol3'] = three
    s['y_sustain'] = (s.mlb_vol3 >= 300).astype(int)        # 300 plate appearances, or 300 outs (100 innings)
    s['avail_next'] = s.season + 1 <= CURRENT
    s['avail_mlb2'] = s.season + 2 <= CURRENT
    s['avail_sustain'] = s.season + 3 <= CURRENT
    return s


# ----------------------------------------------------------------------------- readiness models
OUTCOMES = {
    'next': dict(y='y_next', avail='avail_next', label='Plays at a higher level next season', test=(2021, 2025)),
    'mlb2': dict(y='y_mlb2', avail='avail_mlb2', label='Reaches MLB within two seasons', test=(2021, 2024)),
    'sustain': dict(y='y_sustain', avail='avail_sustain', label='Sustained MLB time within three seasons', test=(2021, 2023)),
}
TRAIN_END, VALID = 2016, (2017, 2018)
PERF_H = ['k_top', 'bb_top', 'iso_top', 'babip_top', 'ops_top', 'ops_all', 'sba_top']
PERF_P = ['k_top', 'bb_top', 'hr_top', 'gb_top', 'fip_top', 'era_top']


def cohort(s, key):
    base = ~s.veteran & ~s.censored & (s.season != 2019) & (s.lvl < 6)
    if key == 'next':
        return base & ~s.mlb_any
    if key == 'mlb2':
        return base & ~s.mlb_any & (s.mlb_seasons_before == 0)
    return base


def design(s, kind):
    """Model inputs. Indexes are 100 = league average and shrunk toward 100 for small samples."""
    X = pd.DataFrame(index=s.index)
    for lv in range(0, 6):
        X[f'lvl_{lv}'] = (s.lvl == lv).astype(float)
    X['age_rel'] = s.age_rel.fillna(0).clip(-6, 8)
    X['age_rel2'] = X.age_rel ** 2
    X['log_n_top'] = np.log1p(s.n_top)
    X['log_n_all'] = np.log1p(s.n_all)
    perf = PERF_H if kind == 'h' else PERF_P
    for c in perf:
        X[c] = (s[c].fillna(100).clip(20, 300) - 100) / 100
    if kind == 'h':
        for g in ('C', 'MI', 'CI', 'OF', 'DH'):
            X['pos_' + g] = (s.pos == g).astype(float)
        key_perf = 'ops_top'
    else:
        X['gs_share'] = s.gs_share.fillna(0)
        X['log_ip'] = np.log1p(s.ip.fillna(0))
        X['kbb_top'] = X.k_top - X.bb_top
        key_perf = 'kbb_top'
    X['pro_years'] = s.pro_years.clip(0, 12)
    X['up_in_season'] = s.up_in_season
    X['step'] = s.step.clip(-2, 3)
    X['new'] = s.new
    for lv in range(0, 6):
        X[f'age_x_{lv}'] = X[f'lvl_{lv}'] * X.age_rel
        X[f'perf_x_{lv}'] = X[f'lvl_{lv}'] * X[key_perf]
    return X


BASE_COLS = [f'lvl_{lv}' for lv in range(6)] + ['age_rel', 'age_rel2'] + [f'age_x_{lv}' for lv in range(6)]


def _fit_lr(X, y, C=1.0):
    from sklearn.linear_model import LogisticRegression
    mu, sd = X.mean(0), X.std(0).replace(0, 1)
    lr = LogisticRegression(C=C, max_iter=5000).fit((X - mu) / sd, y)
    return dict(mu=mu, sd=sd, lr=lr)


def _pred_lr(m, X):
    return m['lr'].predict_proba((X - m['mu']) / m['sd'])[:, 1]


def _ll(y, p):
    p = np.clip(p, 1e-6, 1 - 1e-6)
    return -(y * np.log(p) + (1 - y) * np.log(1 - p))


def _boot(diff, pid, rng, n=1000):
    uniq, inv = np.unique(pid, return_inverse=True)
    tot, cnt = np.bincount(inv, weights=diff), np.bincount(inv)
    b = [tot[k].sum() / cnt[k].sum() for k in (rng.integers(0, len(uniq), len(uniq)) for _ in range(n))]
    lo, hi = np.percentile(b, [2.5, 97.5])
    return round(float(lo), 5), round(float(hi), 5)


def _calib(y, p, bins=10):
    q = pd.qcut(p, bins, labels=False, duplicates='drop')
    return [[round(float(p[q == k].mean()), 4), round(float(y[q == k].mean()), 4), int((q == k).sum())] for k in sorted(set(q))]


def evaluate(s, kind):
    """Fit on 2006-2016, check on 2017-2018 and test on 2021 onward, against two simpler baselines."""
    from sklearn.ensemble import HistGradientBoostingClassifier
    from sklearn.metrics import roc_auc_score
    rng = np.random.default_rng(SEED)
    X = design(s, kind)
    res = {}
    for key, o in OUTCOMES.items():
        c = cohort(s, key) & s[o['avail']]
        tr = c & (s.season <= TRAIN_END)
        va = c & s.season.between(*VALID)
        te = c & s.season.between(*o['test'])
        y = s[o['y']].to_numpy()
        m = _fit_lr(X[tr], y[tr])
        b = _fit_lr(X.loc[tr, BASE_COLS], y[tr])
        lvl_rate = s[tr].groupby('lvl')[o['y']].mean()
        gb = HistGradientBoostingClassifier(max_iter=300, learning_rate=0.06, random_state=SEED).fit(X[tr], y[tr])
        out = dict(label=o['label'], train=int(tr.sum()), valid=int(va.sum()), test=int(te.sum()),
                   train_rate=round(float(y[tr].mean()), 4), test_rate=round(float(y[te].mean()), 4), test_seasons=list(o['test']))
        for name, mask in (('valid', va), ('test', te)):
            yy = y[mask]
            p = _pred_lr(m, X[mask]); pb = _pred_lr(b, X.loc[mask, BASE_COLS]); pl = s.loc[mask, 'lvl'].map(lvl_rate).to_numpy()
            pg = gb.predict_proba(X[mask])[:, 1]
            lm, lb, ll, lg = _ll(yy, p), _ll(yy, pb), _ll(yy, pl), _ll(yy, pg)
            pid = s.loc[mask, 'player_id'].to_numpy()
            r = dict(n=int(mask.sum()), rate=round(float(yy.mean()), 4),
                     logloss=dict(level=round(float(ll.mean()), 5), level_age=round(float(lb.mean()), 5), model=round(float(lm.mean()), 5), trees=round(float(lg.mean()), 5)),
                     auc=dict(level=round(float(roc_auc_score(yy, pl)), 4), level_age=round(float(roc_auc_score(yy, pb)), 4),
                              model=round(float(roc_auc_score(yy, p)), 4), trees=round(float(roc_auc_score(yy, pg)), 4)),
                     brier=dict(level=round(float(((pl - yy) ** 2).mean()), 5), model=round(float(((p - yy) ** 2).mean()), 5)),
                     gain_vs_level_age=round(float((lb - lm).mean()), 5))
            r['gain_lo'], r['gain_hi'] = _boot(lb - lm, pid, rng)
            if name == 'test':
                r['calibration'] = _calib(yy, p)
                lv = s.loc[mask, 'lvl'].to_numpy()
                r['by_level'] = {LEVEL[int(k)]: dict(n=int((lv == k).sum()), rate=round(float(yy[lv == k].mean()), 4), mean_pred=round(float(p[lv == k].mean()), 4),
                                                     auc=round(float(roc_auc_score(yy[lv == k], p[lv == k])), 3) if 0 < yy[lv == k].sum() < (lv == k).sum() else None)
                                 for k in sorted(set(lv))}
                sea = s.loc[mask, 'season'].to_numpy()
                r['by_season'] = {int(k): dict(n=int((sea == k).sum()), rate=round(float(yy[sea == k].mean()), 4), mean_pred=round(float(p[sea == k].mean()), 4)) for k in sorted(set(sea))}
            out[name] = r
        res[key] = out
        print(kind, key, json.dumps({k: out[k] for k in ('train', 'test', 'train_rate', 'test_rate')}), json.dumps(out['test']['logloss']), json.dumps(out['test']['auc']), out['test']['gain_lo'], out['test']['gain_hi'])
    return res


# ----------------------------------------------------------------------------- MLB translations
TR_H = ['k', 'bb', 'iso', 'babip', 'hr']
TR_P = ['k', 'bb', 'hr', 'gb']
ERAS = {'2006-2019': (2006, 2019), '2021-2026': (2021, 2026)}


def mlb_league(mlb, kind):
    """MLB league rates by season, leaving out pitchers batting."""
    d = mlb[mlb.position != 'P'] if kind == 'h' else mlb
    cols = ['plateAppearances', 'atBats', 'hits', 'doubles', 'triples', 'homeRuns', 'baseOnBalls', 'hitByPitch', 'strikeOuts', 'sacFlies', 'totalBases',
            'stolenBases', 'caughtStealing'] if kind == 'h' else ['battersFaced', 'outs', 'hits', 'homeRuns', 'baseOnBalls', 'hitBatsmen', 'strikeOuts', 'earnedRuns', 'groundOuts', 'airOuts']
    lg = d.groupby('season')[cols].sum().reset_index()
    lg = hit_rates(lg) if kind == 'h' else pit_rates(lg)
    if kind == 'p':
        lg['fip_c'] = lg.era - lg.fip_raw
        lg['bf_per_ip'] = lg.battersFaced / lg.ip
        lg['hbp'] = lg.hitBatsmen / lg.battersFaced
    else:
        lg['hbp'] = lg.hitByPitch / lg.plateAppearances
    return lg.set_index('season')


def translations(milb, mlb_rows, kind, min_n=100):
    """Level-to-MLB factors from players who played at a level and in MLB.

    Each factor compares a player's MLB rate, relative to the MLB league that season, with his rate
    at the level, relative to that league. Pairs use the same season or the next one, weighted by
    the harmonic mean of the two samples, so a pair counts for little unless both samples are large. Fit on 2006-2018 pairs and tested on 2021 onward, where the MLB
    season is the next one, so the test is a forecast.
    """
    stats = TR_H if kind == 'h' else TR_P
    lg = mlb_league(mlb_rows, kind)
    m = (hit_rates if kind == 'h' else pit_rates)(mlb_rows[mlb_rows.position != 'P'] if kind == 'h' else mlb_rows.copy())
    m = m.groupby(['player_id', 'season']).sum(numeric_only=True).reset_index()
    m = (hit_rates if kind == 'h' else pit_rates)(m)
    for s in stats:
        m[s + '_mi'] = m[s] / m.season.map(lg[s])
    m = m[m.n >= min_n][['player_id', 'season', 'n'] + [s + '_mi' for s in stats]]
    a = milb[(milb.n >= min_n) & (milb.lvl >= 2) & (milb.numTeams == 1)][['player_id', 'season', 'lvl', 'n'] + [s + '_i' for s in stats]]
    pairs = []
    for lag in (0, 1):
        x = a.merge(m.assign(season=m.season - lag), on=['player_id', 'season'], suffixes=('', '_mlb'))
        pairs.append(x.assign(lag=lag))
    p = pd.concat(pairs, ignore_index=True)
    p['w'] = 2 / (1 / p.n + 1 / p.n_mlb)
    out = dict(pairs=int(len(p)), factors={}, test={})
    fit = p[p.season <= 2018]
    for lv in sorted(p.lvl.unique()):
        f = fit[fit.lvl == lv]
        out['factors'][LEVEL[int(lv)]] = dict(pairs=int(len(f)), **{s: round(float((f.w * f[s + '_mi']).sum() / (f.w * f[s + '_i'] / 100).sum()), 3) for s in stats})
    # recent era factors, used for 2026 translations
    rec = p[p.season >= 2021]
    out['factors_recent'] = {LEVEL[int(lv)]: dict(pairs=int(len(f)), **{s: round(float((f.w * f[s + '_mi']).sum() / (f.w * f[s + '_i'] / 100).sum()), 3) for s in stats})
                             for lv, f in rec.groupby('lvl') if len(f) >= 30}
    # How far to pull a translated rate back toward the MLB average, fit on 2006-2018 forecast pairs.
    fac_of = lambda d, s: d.lvl.map({lv: out['factors'][LEVEL[int(lv)]][s] for lv in d.lvl.unique()})
    tr = p[(p.season <= 2017) & (p.lag == 1)]
    out['regress'] = {}
    for s in stats:
        x = fac_of(tr, s) * tr[s + '_i'] / 100 - 1
        y = tr[s + '_mi'] - 1
        ok = np.isfinite(x) & np.isfinite(y)
        out['regress'][s] = round(float((tr.w[ok] * x[ok] * y[ok]).sum() / (tr.w[ok] * x[ok] ** 2).sum()), 3)
    # Forecast test: level season t, MLB season t + 1, t >= 2021, with factors and regression from 2006-2018.
    t = p[(p.season >= 2021) & (p.lag == 1)]
    res = {}
    for s in stats:
        x = fac_of(t, s) * t[s + '_i'] / 100
        pred = 1 + out['regress'][s] * (x - 1)
        actual = t[s + '_mi']
        lg1 = (t.season + 1).map(lg[s])
        w = t.n_mlb
        ok = np.isfinite(pred) & np.isfinite(actual)
        mae = lambda q: round(float(np.average((q[ok] - actual[ok]).abs() * lg1[ok], weights=w[ok])), 4)
        res[s] = dict(pairs=int(ok.sum()), mae_translated=mae(pred), mae_unregressed=mae(x), mae_raw=mae(t[s + '_i'] / 100),
                      mae_league=mae(pd.Series(1.0, index=t.index)), r=round(float(np.corrcoef(pred[ok], actual[ok])[0, 1]), 3))
    out['test'] = res
    return out, lg


DRIVER_GROUPS_H = {'Level': ['lvl_'], 'Age for level': ['age_rel', 'age_x_'], 'Strikeouts': ['k_top'], 'Walks': ['bb_top'], 'Power': ['iso_top'],
                   'Balls in play': ['babip_top'], 'Overall production': ['ops_top', 'ops_all', 'perf_x_'], 'Speed': ['sba_top'],
                   'Playing time': ['log_n_'], 'Position': ['pos_'], 'Years in pro ball': ['pro_years', 'new'], 'Moved up': ['up_in_season', 'step']}
DRIVER_GROUPS_P = {'Level': ['lvl_'], 'Age for level': ['age_rel', 'age_x_'], 'Strikeouts': ['k_top'], 'Walks': ['bb_top'], 'Home runs': ['hr_top'],
                   'Ground balls': ['gb_top'], 'Run prevention': ['fip_top', 'era_top'], 'Strikeouts minus walks': ['kbb_top', 'perf_x_'],
                   'Workload': ['log_n_', 'log_ip', 'gs_share'], 'Years in pro ball': ['pro_years', 'new'], 'Moved up': ['up_in_season', 'step']}


def group_of(col, groups):
    for g, prefixes in groups.items():
        if any(col == p or col.startswith(p) for p in prefixes):
            return g
    return 'Other'


def production(s, kind):
    """Refit each model on every season with a complete outcome window, and score 2026.

    The 80% interval reflects uncertainty in the fitted coefficients only (from the inverse of the
    penalized information matrix), not the chance element in what happens to the player.
    """
    X = design(s, kind)
    now = s.season == CURRENT
    groups = DRIVER_GROUPS_H if kind == 'h' else DRIVER_GROUPS_P
    models, preds = {}, {}
    for key, o in OUTCOMES.items():
        c = cohort(s, key) & s[o['avail']]
        m = _fit_lr(X[c], s.loc[c, o['y']].to_numpy())
        Z = ((X - m['mu']) / m['sd']).to_numpy()
        coef, b0 = m['lr'].coef_[0], m['lr'].intercept_[0]
        Zc = np.hstack([np.ones((c.sum(), 1)), Z[c.to_numpy()]])
        pc = 1 / (1 + np.exp(-(Zc[:, 1:] @ coef + b0)))
        H = (Zc * (pc * (1 - pc))[:, None]).T @ Zc + np.diag([0.0] + [1.0] * len(coef))   # C = 1
        cov = np.linalg.inv(H)
        Zn = np.hstack([np.ones((now.sum(), 1)), Z[now.to_numpy()]])
        eta = Zn[:, 1:] @ coef + b0
        se = np.sqrt(np.einsum('ij,jk,ik->i', Zn, cov, Zn))
        sig = lambda v: 1 / (1 + np.exp(-v))
        preds[key] = pd.DataFrame(dict(p=sig(eta), lo=sig(eta - 1.2816 * se), hi=sig(eta + 1.2816 * se)), index=s.index[now])
        contrib = pd.DataFrame(Z[now.to_numpy()] * coef, columns=X.columns, index=s.index[now])
        preds[key + '_drivers'] = contrib.T.groupby([group_of(col, groups) for col in X.columns]).sum().T
        models[key] = dict(fit_rows=int(c.sum()), fit_seasons=sorted(int(y) for y in s.loc[c, 'season'].unique()), rate=round(float(s.loc[c, o['y']].mean()), 4),
                           features=list(X.columns), mean=[round(float(v), 6) for v in m['mu']], scale=[round(float(v), 6) for v in m['sd']],
                           coef=[round(float(v), 6) for v in coef], intercept=round(float(b0), 6))
    return models, preds


# ----------------------------------------------------------------------------- comparables
COMP_H = dict(age_rel=1.2, k_top=1.0, bb_top=0.8, iso_top=1.0, ops_top=1.0, babip_top=0.4, sba_top=0.4, log_n_top=0.5)
COMP_P = dict(age_rel=1.2, k_top=1.0, bb_top=0.9, hr_top=0.4, gb_top=0.5, fip_top=0.6, gs_share=0.6, log_n_top=0.5)


def comparables(s, kind, k=6):
    """For each 2026 player, the most similar seasons from 2006-2018 at the same level, with what happened next."""
    from sklearn.neighbors import NearestNeighbors
    wts = COMP_H if kind == 'h' else COMP_P
    f = s.assign(log_n_top=np.log1p(s.n_top))
    hist = f[cohort(f, 'sustain') & (f.season <= 2018)]
    now = f[(f.season == CURRENT) & ~f.veteran]
    cols = list(wts)
    out = {}
    for lv in range(6):
        H, N = hist[hist.lvl == lv], now[now.lvl == lv]
        if not len(H) or not len(N):
            continue
        mu, sd = H[cols].mean(), H[cols].std().replace(0, 1)
        w = np.array([wts[c] for c in cols])
        A = ((H[cols].fillna(mu) - mu) / sd).to_numpy() * w
        Bm = ((N[cols].fillna(mu) - mu) / sd).to_numpy() * w
        nn = NearestNeighbors(n_neighbors=min(k, len(H))).fit(A)
        dist, idx = nn.kneighbors(Bm)
        for i, ix in enumerate(N.index):
            out[ix] = [(H.index[j], round(float(100 * math.exp(-dd / 2)), 1)) for j, dd in zip(idx[i], dist[i])]
    return out


def career(mlb, kind):
    """MLB totals in the window for each player, for comparable-player outcomes."""
    if kind == 'h':
        g = mlb.groupby('player_id')[['plateAppearances', 'atBats', 'hits', 'baseOnBalls', 'hitByPitch', 'sacFlies', 'totalBases', 'homeRuns']].sum()
        ops = (g.hits + g.baseOnBalls + g.hitByPitch) / (g.atBats + g.baseOnBalls + g.hitByPitch + g.sacFlies).where(g.plateAppearances > 0) + g.totalBases / g.atBats.where(g.atBats > 0)
        return pd.DataFrame(dict(vol=g.plateAppearances, rate=ops))
    g = mlb.groupby('player_id')[['outs', 'earnedRuns', 'battersFaced']].sum()
    return pd.DataFrame(dict(vol=g.outs / 3, rate=9 * g.earnedRuns / (g.outs / 3).where(g.outs > 0)))


# ----------------------------------------------------------------------------- percentiles and development priorities
PCT_H = [('contact', 'k_raw', -1, 'Contact', 'Strikeout rate, lower is better'), ('discipline', 'bb_raw', 1, 'Plate discipline', 'Walk rate'),
         ('power', 'iso_raw', 1, 'Power', 'Isolated power (SLG minus AVG)'), ('babip', 'babip_raw', 1, 'Balls in play', 'Average on balls in play'),
         ('speed', 'sba_raw', 1, 'Base-stealing activity', 'Steal attempts per time on first'), ('production', 'ops_i_raw', 1, 'Overall production', 'OPS relative to his league'),
         ('age', 'age_rel', -1, 'Age for level', 'Younger than the level average ranks higher')]
PCT_P = [('strikeouts', 'k_raw', 1, 'Strikeouts', 'Strikeout rate'), ('control', 'bb_raw', -1, 'Control', 'Walk rate, lower is better'),
         ('kbb', 'kbb_raw', 1, 'Strikeouts minus walks', 'K% minus BB%'), ('hr', 'hr_raw', -1, 'Home run prevention', 'Home runs per batter faced, lower is better'),
         ('gb', 'gb_raw', 1, 'Ground balls', 'Ground outs per ground and air out'), ('fip', 'fip_raw', -1, 'FIP', "Fielding-independent pitching on his league's scale, lower is better"),
         ('age', 'age_rel', -1, 'Age for level', 'Younger than the level average ranks higher')]
MIN_PCT = 100


def percentiles(s, kind):
    """2026 percentile of each measure among players at the same level with 100+ PA or batters faced."""
    defs = PCT_H if kind == 'h' else PCT_P
    now = s[s.season == CURRENT]
    out = pd.DataFrame(index=now.index)
    for key, col, sign, *_ in defs:
        vals = []
        for lv, g in now.groupby('lvl'):
            peers = g.loc[g.n_top >= MIN_PCT, col].dropna().to_numpy() * sign
            v = g[col].to_numpy() * sign
            pct = [(100 * (peers < x).mean() + 50 * (peers == x).mean()) if len(peers) >= 20 and np.isfinite(x) else np.nan for x in v]
            vals.append(pd.Series(pct, index=g.index))
        out[key] = pd.concat(vals)
    return out


def support(n):
    return 'Strong' if n >= 300 else 'Moderate' if n >= 150 else 'Limited'


def priorities(row, pct, prev, kind):
    """Statistical development flags as codes with their evidence. The page turns each into a sentence
    saying what the numbers show and what would confirm it (PRIORITY_TEXT in src/prospects.js)."""
    out = []
    n = row.n_top
    sup = support(n)
    add = lambda code, vals, sp=None: out.append(dict(code=code, sup=sp or sup, vals=[None if v is None or not np.isfinite(v) else int(round(v)) for v in vals]))
    if kind == 'h':
        if pct.contact <= 25:
            add('contact', [1000 * row.k_raw, pct.contact])
        if pct.discipline <= 25:
            add('discipline', [1000 * row.bb_raw, pct.discipline])
        if pct.power <= 25 and row.pos not in ('C', 'MI'):
            add('power', [1000 * row.iso_raw, pct.power])
        # 3.5: same level in both seasons. Without that, most drops came from a promotion, and the historical
        # test found flagged players reached MLB more often, not less (development.validate).
        if prev is not None and prev.lvl == row.lvl and prev.n_top >= 200 and n >= 200 and row.iso_top < prev.iso_top - 15:
            add('power_drop', [prev.iso_top, row.iso_top])
        if pct.babip >= 90 and n >= 150:
            add('babip', [1000 * row.babip_raw, pct.babip])
        if pct.speed >= 80 and n >= 150:
            add('speed', [pct.speed])
        if pct.production >= 80 and n >= 200:
            add('promote', [row.ops_i_raw, pct.production])
    else:
        if pct.control <= 25:
            add('command', [1000 * row.bb_raw, pct.control])
        if pct.strikeouts <= 25:
            add('bats', [1000 * row.k_raw, pct.strikeouts])
        if pct.hr <= 20 and n >= 150:
            add('hr', [1000 * row.hr_raw, pct.hr], 'Limited' if n < 400 else sup)
        if row.era_raw - row.fip_raw >= 1.5 and n >= 150:
            add('luck', [100 * row.era_raw, 100 * row.fip_raw])
        if row.gs_share >= 0.6 and row.ip < 80 and row.lvl >= 2:
            add('innings', [100 * row.gs_share, row.ip], 'Moderate')
        if pct.kbb >= 80 and n >= 200:
            add('promote', [1000 * row.kbb_raw, pct.kbb])
    if row.age_rel >= 2 and n >= 150:
        add('old', [10 * row.age_rel])
    if row.age_rel <= -2 and n >= 150:
        add('young', [-10 * row.age_rel])
    if n < 100:
        add('small', [n], 'Limited')
    return out


# ----------------------------------------------------------------------------- MLB-equivalent lines
def mle(row, tr, lg_mlb, kind):
    """What his 2026 line at his top level translates to in MLB terms, pulled toward the MLB average."""
    lv = LEVEL[int(row.lvl)]
    fac = tr['factors_recent'].get(lv) or tr['factors'].get(lv)
    if fac is None or row.lvl < 3 or row.n_top < 100:
        return None
    L = lg_mlb.loc[CURRENT]
    r = {}
    for s in (TR_H if kind == 'h' else TR_P):
        idx = row[s + '_raw'] / row['lg_' + s] if ('lg_' + s) in row and row['lg_' + s] else np.nan
        if not np.isfinite(idx):
            return None
        r[s] = L[s] * (1 + tr['regress'][s] * (fac[s] * idx - 1))
    if kind == 'h':
        hbp = L.hbp
        ab = 1 - r['bb'] - hbp
        hits = r['hr'] + r['babip'] * (ab - r['k'] - r['hr'])
        avg = hits / ab
        obp = hits + r['bb'] + hbp
        return dict(level=lv, k=round(r['k'], 3), bb=round(r['bb'], 3), iso=round(r['iso'], 3), avg=round(avg, 3), obp=round(obp, 3), slg=round(avg + r['iso'], 3),
                    basis='recent' if lv in tr['factors_recent'] else 'all')
    fip = (13 * r['hr'] + 3 * (r['bb'] + L.hbp) - 2 * r['k']) * L.bf_per_ip + L.fip_c
    return dict(level=lv, k=round(r['k'], 3), bb=round(r['bb'], 3), hr=round(r['hr'], 3), gb=round(r['gb'], 3), fip=round(fip, 2),
                basis='recent' if lv in tr['factors_recent'] else 'all')


def mle_array(m, kind):
    if m is None:
        return None
    lv = [k for k, v in LEVEL.items() if v == m['level']][0]
    vals = [m['k'], m['bb'], m['iso'], m['avg'], m['obp'], m['slg']] if kind == 'h' else [m['k'], m['bb'], m['hr'], m['gb'], m['fip'] / 10]
    return [lv, int(m['basis'] == 'recent')] + [int(round(1000 * v)) for v in vals]


LAHMAN_COL = dict(gamesPlayed='G', gamesStarted='GS', outs='IPouts', earnedRuns='ER', homeRuns='HR', baseOnBalls='BB',
                  hitBatsmen='HBP', strikeOuts='SO', battersFaced='BFP')


def lahman_check(mlb_p):
    """MLB pitching totals in the package against the Lahman figures behind the 3.2 bullpen study.

    The package's spot-check file names the player-seasons and statistics. Both sides are read here
    again: the Lahman value from data/transitions.csv (the study's own extract) and the Stats API
    value from the MLB pitching file, so the check does not rely on the package's own match column.
    """
    spot = pd.read_csv(MILB / 'source' / 'v3_3_1_spot_check.csv', encoding='utf-8-sig')
    tr = pd.read_csv(ROOT / 'data' / 'transitions.csv')
    rows = []
    for r in spot.itertuples():
        lah = None
        for x in tr[tr.name == r.player_name].itertuples():
            if x.year == r.season:
                lah = getattr(x, 'b_' + LAHMAN_COL[r.metric])
            elif x.year == r.season + 1:
                lah = getattr(x, 'a_' + LAHMAN_COL[r.metric])
        api = mlb_p[(mlb_p.player_id == r.player_id) & (mlb_p.season == r.season)][r.metric]
        api = None if api.empty else int(api.iloc[0])
        rows.append(dict(pitcher=r.player_name, season=int(r.season), stat=r.metric, lahman=None if lah is None else int(lah), stats_api=api,
                         passed=lah is not None and api is not None and int(lah) == api))
    return dict(checked=len(rows), passed=sum(x['passed'] for x in rows), pitcher_seasons=len({(x['pitcher'], x['season']) for x in rows}), rows=rows)


def savant_check():
    """MLB pitching rows for the 3.3.1 lab's pitchers against Savant's pitch-by-pitch exports."""
    man = json.loads((ROOT / 'data' / 'arsenal' / 'savant' / 'MANIFEST.json').read_text())
    sv = pd.concat([pd.read_csv(ROOT / 'data' / 'arsenal' / 'savant' / m['file'], low_memory=False) for m in man.values()])
    pa = sv[sv.events.notna() & ~sv.events.isin(['truncated_pa', 'caught_stealing_2b', 'caught_stealing_3b', 'caught_stealing_home', 'pickoff_1b', 'pickoff_2b',
                                                    'pickoff_3b', 'pickoff_caught_stealing_2b', 'pickoff_caught_stealing_3b', 'pickoff_caught_stealing_home', 'stolen_base_2b', 'wild_pitch', 'passed_ball'])]
    g = pa.groupby(['pitcher', 'game_year'])
    t = pd.DataFrame(dict(battersFaced=g.size(), strikeOuts=g.events.apply(lambda e: e.isin(['strikeout', 'strikeout_double_play']).sum()),
                          baseOnBalls=g.events.apply(lambda e: e.isin(['walk', 'intent_walk']).sum()), homeRuns=g.events.apply(lambda e: (e == 'home_run').sum()),
                          hitBatsmen=g.events.apply(lambda e: (e == 'hit_by_pitch').sum()))).reset_index()
    t['gamesPitched'] = t.apply(lambda r: sv[(sv.pitcher == r.pitcher) & (sv.game_year == r.game_year)].game_pk.nunique(), axis=1)
    mp = pd.read_csv(MILB / 'MLB_pitching_2006-2026.csv.gz', encoding='utf-8-sig', low_memory=False)
    rows = []
    for _, r in t.iterrows():
        m = mp[(mp.player_id == r.pitcher) & (mp.season == r.game_year)]
        if not len(m):
            continue
        m = m.iloc[0]
        for c in ('gamesPitched', 'battersFaced', 'strikeOuts', 'baseOnBalls', 'homeRuns', 'hitBatsmen'):
            rows.append(dict(pitcher=m.player_name, season=int(r.game_year), stat=c, savant=int(r[c]), stats_api=int(m[c]), passed=int(r[c]) == int(m[c])))
    return rows


# ----------------------------------------------------------------------------- page payload
def versions():
    import platform
    import scipy
    import sklearn
    return dict(python=platform.python_version(), numpy=np.__version__, pandas=pd.__version__, scipy=scipy.__version__, scikit_learn=sklearn.__version__)


def r3(v, k=3):
    return None if v is None or (isinstance(v, float) and not np.isfinite(v)) or pd.isna(v) else round(float(v), k)


def build():
    OUT.mkdir(parents=True, exist_ok=True)
    src = load()
    present, lvl_any, mlb_any = participation(src)
    res, clean_log = clean(src)
    h = hit_rates(res['MiLB_hitting'])
    p = pit_rates(res['MiLB_pitching'])
    lgh, lvh = context(h, 'h')
    lgp, lvp = context(p, 'p')
    lvl_lg = dict(h=level_table(h, lvh, 'h'), p=level_table(p, lvp, 'p'))
    h = add_context(h, lgh, lvh, 'h')
    p = add_context(p, lgp, lvp, 'p')
    # 3.4.1: the shrinkage constants come from training seasons only (2006-2016). The all-season
    # values are kept for comparison on the method page.
    rel = dict(h=reliability(h, 'h', last=TRAIN_END), p=reliability(p, 'p', last=TRAIN_END))
    rel_all = dict(h=reliability(h, 'h'), p=reliability(p, 'p'))
    h, p = shrink(h, rel['h'], 'h'), shrink(p, rel['p'], 'p')
    mh, mp = hit_rates(res['MLB_hitting']), pit_rates(res['MLB_pitching'])
    inferred, org_info = infer_orgs(h, p)
    org, affil = verified_affiliates(org_info['teams'])
    agree = sum(r['agrees'] for r in affil)
    print('clubs from MLB.com:', len(org), 'teams; the inferred match agrees on', agree, 'of', len(affil))
    data = {'h': (h, mh), 'p': (p, mp)}
    import development as DV
    dev = dict(eval={}, models={}, pathways={}, changes={}, bench={}, achieve={}, flagval={}, benchval={}, pace={})
    evals, models, trans, lg_mlb, players, comps_table, comp_ix, driver_groups = {}, {}, {}, {}, [], [], {}, {}
    team_names = []
    team_ix = lambda nm: team_names.index(nm) if nm in team_names else (team_names.append(nm) or len(team_names) - 1)
    hist_rates = {}
    for kind, (d, mlb_rows) in data.items():
        s, mlb = player_seasons(d, mh, mp, kind)
        s = outcomes(s, mlb, kind)
        top = d.loc[d.groupby(['player_id', 'season']).lvl.idxmax()].set_index(['player_id', 'season'])
        for c in ([f'lg_{x}' for x in TR_H] if kind == 'h' else [f'lg_{x}' for x in TR_P]):
            s[c] = s.set_index(['player_id', 'season']).index.map(top[c])
        s = DV.add_next(s, d, kind, present)
        evals[kind] = evaluate(s, kind)
        models[kind], preds = production(s, kind)
        trans[kind], lg_mlb[kind] = translations(d, mlb_rows, kind)
        comps = comparables(s, kind)
        # one percentile routine for 2026 and for history, so the profile flags and their historical test use identical numbers
        pc_hist = DV.pct_all(s, kind)
        pct = pc_hist[s.season == CURRENT]
        car = career(mlb_rows, kind)
        tier, agebin = DV.tiers(s, pc_hist, kind)
        dev['eval'][kind], dev_pred, dev['models'][kind] = DV.fit_dev(s, kind)
        dev['pathways'][kind] = DV.pathways(s, kind, tier, agebin, lvl_any, mlb_any, present)
        dev['changes'][kind] = DV.change_quantiles(s, kind)
        dev['bench'][kind] = DV.benchmarks(s, kind)
        dev['achieve'][kind] = DV.achieve_table(s, pc_hist, kind)
        dev['flagval'][kind] = DV.validate(s, pc_hist, kind, tier, agebin)
        dev['benchval'][kind] = DV.validate_benchmarks(s, pc_hist, kind, tier, agebin)
        reg = s[(s.season == CURRENT) & ~s.veteran]
        if kind == 'h':
            dev['pace']['h'] = int(reg[reg.n_all >= 350].n_all.median())
        else:
            dev['pace']['SP'] = int(reg[(reg.gs_share >= 0.5) & (reg.n_all >= 300)].n_all.median())
            dev['pace']['RP'] = int(reg[(reg.gs_share < 0.5) & (reg.n_all >= 150)].n_all.median())
        # historical success by level and age for level
        hist = s[cohort(s, 'mlb2') & s.avail_mlb2 & (s.season <= 2018)]
        bins = [-99, -2, -1, 0, 1, 2, 99]
        lab = ['2+ younger', '1-2 younger', '0-1 younger', '0-1 older', '1-2 older', '2+ older']
        hist = hist.assign(ab=pd.cut(hist.age_rel, bins, labels=lab))
        hist_rates[kind] = [dict(level=LEVEL[int(lv)], bin=str(b), n=int(len(g)), mlb2=round(float(g.y_mlb2.mean()), 4), next=round(float(g.y_next.mean()), 4))
                            for (lv, b), g in hist.groupby(['lvl', 'ab'], observed=True) if len(g) >= 30]
        prev_of = {(r.player_id, r.season): r for r in s[s.season == CURRENT - 1].itertuples()}
        hist_by = {k: v for k, v in d.sort_values(['season', 'lvl']).groupby('player_id')}
        mlb_by = {k: v for k, v in mlb_rows.groupby('player_id')}
        groups = list(DRIVER_GROUPS_H if kind == 'h' else DRIVER_GROUPS_P) + ['Other']
        pdefs = PCT_H if kind == 'h' else PCT_P
        now = s[s.season == CURRENT]
        # 3.4.1: 2026 players are scored under the same eligibility rules the training cohorts used,
        # so a player who has already appeared in MLB gets no "reaches MLB" estimate.
        elig = {key: cohort(s, key) for key in OUTCOMES}
        I = lambda v, k=1000: None if v is None or pd.isna(v) or not np.isfinite(v) else int(round(float(v) * k))
        for ix, row in now.iterrows():
            pid = int(row.player_id)
            hrows = []
            for x in hist_by[pid].itertuples():
                base = [int(x.season), int(x.lvl), team_ix(x.reported_team_name), I(x.age, 1), int(x.n)]
                if kind == 'h':
                    base += [I(x.k), I(x.bb), I(x.iso), I(x.babip), I(x.obp), I(x.slg), I(x.ops_i, 1), int(x.homeRuns), int(x.stolenBases or 0), I(x.age_rel, 10)]
                else:
                    base += [I(x.ip, 10), I(x.k), I(x.bb), I(x.hr), I(x.gb), I(x.era, 100), I(x.fip, 100), int(x.gamesStarted), int(x.gamesPitched), I(x.age_rel, 10)]
                hrows.append(base)
            mrows = []
            m_ = mlb_by.get(pid)
            if m_ is not None:
                for x in m_.sort_values('season').itertuples():
                    if kind == 'h':
                        mrows.append([int(x.season), int(x.plateAppearances), I(x.k), I(x.bb), I(x.iso), I(x.obp), I(x.slg)])
                    else:
                        mrows.append([int(x.season), I(x.ip, 10), I(x.k), I(x.bb), I(x.era, 100), int(x.gamesStarted), int(x.gamesPitched)])
            prob = {}
            for key in OUTCOMES:
                if elig[key].loc[ix]:
                    pr = preds[key].loc[ix]
                    prob[key] = [I(pr.p), I(pr.lo), I(pr.hi)]
            rows26 = [x for x in hist_by[pid].itertuples() if x.season == CURRENT]
            clubs = sorted({org.get(int(x.reported_team_id)) for x in rows26} - {None})
            multi_any = any(x.numTeams > 1 for x in rows26)
            pc = pct.loc[ix]
            flags = [[f['code'], ['Strong', 'Moderate', 'Limited'].index(f['sup'])] + f['vals'] for f in priorities(row, pc, prev_of.get((row.player_id, CURRENT - 1)), kind)]
            rec = dict(id=pid, k=kind, n=row['name'], o=org.get(int(row.team_id)), t=team_ix(row.team), lv=int(row.lvl), a=I(row.age, 1), ar=I(row.age_rel, 100),
                       nt=int(row.n_top), na=int(row.n_all),
                       # flags: 1 MLB veteran, 2 in MLB in 2026, 4 a 2026 line combines teams, 8 moved up in 2026,
                       # 16 MLB seasons before 2026, 32 career began before the data, 64 2026 rows in two or more clubs
                       f=int(row.veteran) | (int(row.mlb_any) << 1) | (int(multi_any) << 2) | (int(row.up_in_season) << 3) |
                         (int(row.mlb_seasons_before > 0) << 4) | (int(row.censored) << 5) | (int(len(clubs) > 1) << 6),
                       pos=row.pos if kind == 'h' else ('SP' if row.gs_share >= 0.5 else 'RP'), h=hrows, m=mrows,
                       pc=[I(pc[d0[0]], 1) for d0 in pdefs], pr=prob, ml=mle_array(mle(row, trans[kind], lg_mlb[kind], kind), kind), fl=flags,
                       sx=[I(row[c], 10) for c in (PERF_H if kind == 'h' else PERF_P)] + [int(row.pro_years), int(row.step), int(row.new)])
            if len(clubs) > 1:
                rec['oc'] = clubs
            # 3.5: next-season risk and breakout estimates, and the pathway table keys
            rec['rk'] = [I(dev_pred[k_].get(ix)) if ix in dev_pred[k_].index else None for k_ in ('exit', 'decline', 'breakout')]
            rec['tg'] = [None if pd.isna(agebin.loc[ix]) else int(agebin.loc[ix]), None if pd.isna(tier.loc[ix]) else int(tier.loc[ix])]
            if kind == 'p':
                rec['gs'] = I(row.gs_share, 1000)
                rec['ip'] = I(row.ip * 3, 1)   # outs, so innings are exact
            cps = []
            for j, sim in comps.get(ix, []):
                key = (kind, int(j))
                if key not in comp_ix:
                    c = s.loc[j]
                    cv = car.loc[c.player_id] if c.player_id in car.index else None
                    line = [I(c.k_raw), I(c.bb_raw), I(c.iso_raw), I(c.ops_i_raw, 1)] if kind == 'h' else [I(c.k_raw), I(c.bb_raw), I(c.era_raw, 100), I(c.fip_raw, 100)]
                    comp_ix[key] = len(comps_table)
                    comps_table.append([c['name'], int(c.season), int(c.lvl), I(c.age, 1), int(c.n_top)] + line +
                                       [None if pd.isna(c.first_mlb) else int(c.first_mlb), I(cv.vol, 1) if cv is not None else 0,
                                        (I(cv.rate) if kind == 'h' else I(cv.rate, 100)) if cv is not None else None, int(c.y_next), int(c.y_mlb2), int(c.y_sustain),
                                        DV.comp_path(c.player_id, int(c.season), lvl_any, mlb_any, present)])
                cps.append([comp_ix[key], I(sim, 1)])
            rec['cp'] = cps
            players.append(rec)
        driver_groups[kind] = groups
        G = DRIVER_GROUPS_H if kind == 'h' else DRIVER_GROUPS_P
        for key in OUTCOMES:
            models[kind][key]['group'] = [groups.index(group_of(f, G)) for f in models[kind][key]['features']]
    teams = [dict(r, inferred=r['org'], org=r['verified'], org_name=ORG_NAMES.get(r['verified'])) for r in affil]
    age_dist = {}
    for kind, (d, _) in data.items():
        x = d[(d.season == CURRENT)]
        age_dist[kind] = {LEVEL[int(lv)]: [r3(v, 1) for v in np.percentile(g.age.dropna(), [10, 25, 50, 75, 90])] + [r3(np.average(g.age, weights=g.n), 2)] for lv, g in x.groupby('lvl')}
    meta = dict(version='3.4', built_from=json.loads((MILB / 'MANIFEST.json').read_text()), clean=clean_log, reliability=rel,
                orgs=ORG_NAMES, org_check=dict(name_check=org_info['name_check'], one_per_level=org_info['one_per_level'], verified=len(affil), agree=agree,
                               source='https://mlb.com/milb/about/teams/by-affiliate', read='2026-12-30',
                               renames=pd.read_csv(AFFIL / 'renames_2027.csv').to_dict('records')), teams=teams,
                reliability_all=rel_all, versions=versions(),
                outcomes={k: v['label'] for k, v in OUTCOMES.items()}, train_end=TRAIN_END, valid=list(VALID), levels=LEVEL, short=SHORT,
                lahman_check=lahman_check(src['MLB_pitching']),
                savant_check=savant_check(), min_pct=MIN_PCT, rookie_limits=dict(ab=ROOKIE_AB, ip=ROOKIE_OUTS // 3))
    dev['depth'] = DV.mlb_depth(src['MLB_hitting'], src['MLB_pitching'], mh, mp)
    dev['bench_pct'] = DV.BENCH_PCT
    dev['definitions'] = dict(decline=DV.DECLINE, breakout=DV.BREAK)
    dev['participation_versions'] = versions()
    payload = dict(meta=meta, dev=dev, level_league=lvl_lg, eval=evals, models=models, translations=trans, hist_rates=hist_rates, age_dist=age_dist, team_names=team_names, driver_groups=driver_groups,
                   pct_defs=dict(h=[[d[0], d[3], d[4]] for d in PCT_H], p=[[d[0], d[3], d[4]] for d in PCT_P]), players=players, comps=comps_table,
                   mlb_league={k: {str(int(y)): {c: r3(v.loc[y, c], 4) for c in (TR_H if k == 'h' else TR_P)} for y in [CURRENT]} for k, v in lg_mlb.items()})
    (OUT / 'model_evaluation.json').write_text(json.dumps(evals, indent=1))
    (OUT / 'development_evaluation.json').write_text(json.dumps(dict(models=dev['eval'], flags=dev['flagval'], benchmarks=dev['benchval']), indent=1))
    (OUT / 'translations.json').write_text(json.dumps(trans, indent=1))
    (OUT / 'organizations_2026.csv').write_text(pd.DataFrame(teams).to_csv(index=False))
    (OUT / 'checks.json').write_text(json.dumps(dict(clean=clean_log, org_check=meta['org_check'], lahman=meta['lahman_check'], savant=meta['savant_check'], reliability=rel), indent=1))
    pd.DataFrame([dict(player_id=r['id'], kind=r['k'], name=r['n'], org=r['o'], team=team_names[r['t']], level=LEVEL[r['lv']], age=r['a'],
                       **{f'p_{k}': r['pr'][k][0] / 1000 if r['pr'].get(k) else None for k in OUTCOMES}) for r in players]).to_csv(OUT / 'readiness_2026.csv', index=False)
    return payload


def build_page(payload):
    src = ROOT / 'src'
    html = (src / 'prospects.html').read_text()
    html = html.replace('/*__STYLE__*/', (src / 'prospects.css').read_text())
    html = html.replace('/*__JS__*/', (src / 'prospects.js').read_text() + '\n' + (src / 'development.js').read_text())
    # 3.4.1: the data go in as plain JSON. Compressed bytes depend on the zlib build (zlib and zlib-ng
    # give different output), so plain JSON keeps the page identical wherever it is rebuilt.
    raw = json.dumps(payload, separators=(',', ':'), ensure_ascii=False, allow_nan=False).replace('</', '<\\/')
    html = html.replace('__PAYLOAD__', raw)
    (ROOT / 'public' / 'prospect-lab.html').write_text(html, encoding='utf-8')
    return len(html)


if __name__ == '__main__':
    import sys
    payload = build()
    json.dump(payload, open(OUT / 'payload.json', 'w'), separators=(',', ':'), allow_nan=False)
    print('players', len(payload['players']), 'comps', len(payload['comps']))
    if (ROOT / 'src' / 'prospects.html').exists() and '--data-only' not in sys.argv:
        print('page bytes', build_page(payload))
