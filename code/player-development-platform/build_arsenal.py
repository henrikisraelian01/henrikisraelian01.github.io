"""Player Development 3.3.1: Statcast pitch arsenal, pitch-shape and release lab.

Two stages:

    python build_arsenal.py --snapshot DIR   # league stage: needs the three Statcast files (about 130 MB)
    python build_arsenal.py                  # page stage: rebuilds the lab from the small files in data/arsenal

The lab's eight pitchers come from Baseball Savant's own Statcast Search exports, stored in
data/arsenal/savant by import_savant.py. They carry release point, extension, arm angle and spin axis.

The league stage reads the public 2024-2026 Statcast copy that Aidan Eichman pulled from Baseball
Savant's CSV endpoint and committed to github.com/aidaneichman/the-tell (MIT License). Each file is
checked against the SHA-256 published in that repository before it is read. Use --download to fetch
them with git. The stage writes the target pitchers' pitches, league baselines and the whiff model
to data/arsenal. The page stage needs only those files and the standard library plus NumPy and pandas.
"""
import argparse, gzip, hashlib, json, math, re, shutil, subprocess, tempfile
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent
DATA = ROOT / 'data' / 'arsenal'
REPO = 'https://github.com/aidaneichman/the-tell'
COMMIT = 'f1d8e962a8197c1aac154da84d50e201ced79ff2'
SNAPSHOT = {  # file -> SHA-256 published in that repository's README
    'statcast_2024.csv.gz': '54abb08b0dc61d4b6d2b084c2aca5b9726f8707a2ed4ba274fba509338d18e9f',
    'statcast_2025.csv.gz': 'c1a90241f79a652830c172eeedfa1f4ae9322d372c44eaecfeaf56c8c307da06',
    'statcast_2026.csv.gz': 'c7add063183c4354feb9fc28e42979e443454caf023a368e57fc80adb694d03d',
}
SEASONS = (2024, 2025, 2026)          # league baseline seasons
LAB_SEASONS = (2021, 2022, 2024, 2025, 2026)
SAVANT = DATA / 'savant'
COLS = ['game_pk', 'game_date', 'pitcher', 'player_name', 'batter', 'at_bat_number', 'pitch_number', 'pitch_type',
        'balls', 'strikes', 'outs_when_up', 'inning', 'inning_topbot', 'p_throws', 'stand', 'release_speed',
        'release_spin_rate', 'pfx_x', 'pfx_z', 'plate_x', 'plate_z', 'sz_top', 'sz_bot', 'zone', 'description',
        'events', 'launch_speed', 'launch_angle', 'estimated_woba_using_speedangle', 'delta_run_exp']

# Who is in the lab. "study" is the Lahman ID used by the 3.2 bullpen study.
PITCHERS = [
    dict(key='scott', id=681035, name='Christian Scott', group='platform'),
    dict(key='slaten', id=686580, name='Justin Slaten', group='platform'),
    dict(key='ashcraft', id=668933, name='Graham Ashcraft', group='relief2025', study='ashcrgr01'),
    dict(key='bellozo', id=678368, name='Valente Bellozo', group='relief2025', study='bellova01'),
    dict(key='detmers', id=672282, name='Reid Detmers', group='relief2025', study='detmere01'),
    dict(key='flexen', id=623167, name='Chris Flexen', group='relief2025', study='flexech01'),
    dict(key='rodriguez', id=684320, name='Yariel Rodríguez', group='relief2025', study='rodriya01'),
    dict(key='morgan', id=669212, name='Eli Morgan', group='relief2022', study='morgael01'),
]
NAMES = {'FF': '4-Seam Fastball', 'SI': 'Sinker', 'FC': 'Cutter', 'SL': 'Slider', 'ST': 'Sweeper', 'SV': 'Slurve',
         'CU': 'Curveball', 'KC': 'Knuckle Curve', 'CS': 'Slow Curve', 'CH': 'Changeup', 'FS': 'Split-Finger',
         'FO': 'Forkball', 'SC': 'Screwball', 'KN': 'Knuckleball', 'EP': 'Eephus'}
ORDER = list(NAMES)
NOT_PITCHES = {'PO', 'IN', 'AB', 'AS', 'UN', 'XX'}   # pitchouts, intentional balls, automatic balls and strikes
GROUPS = {'FB': ['FF', 'SI'], 'BR': ['FC', 'SL', 'ST', 'SV'], 'CB': ['CU', 'KC', 'CS'], 'OS': ['CH', 'FS', 'FO', 'SC']}
GROUP_OF = {t: g for g, ts in GROUPS.items() for t in ts}
GROUP_NAMES = {'FB': 'Four-seamers and sinkers', 'BR': 'Cutters, sliders and sweepers', 'CB': 'Curveballs', 'OS': 'Changeups and splitters'}
FEATURES = {'FB': ['velo', 'ivb', 'hb', 'spin_k', 'same'],
            **{g: ['velo', 'ivb', 'hb', 'spin_k', 'dvelo', 'divb', 'dhb', 'same'] for g in ('BR', 'CB', 'OS')}}
# Pitch result codes used in the page. Whiffs follow MLB's definition, which counts foul tips.
DESC = {'ball': 'B', 'blocked_ball': 'B', 'pitchout': 'B', 'automatic_ball': 'B', 'intent_ball': 'B',
        'called_strike': 'C', 'automatic_strike': 'C',
        'swinging_strike': 'S', 'swinging_strike_blocked': 'S', 'missed_bunt': 'S',
        'foul_tip': 'T', 'bunt_foul_tip': 'T', 'foul': 'F', 'foul_bunt': 'F', 'foul_pitchout': 'F',
        'hit_into_play': 'X', 'hit_by_pitch': 'H'}
SWING, WHIFF = set('STFX'), set('ST')
EVENT = {'strikeout': 'K', 'strikeout_double_play': 'K', 'walk': 'BB', 'intent_walk': 'BB', 'hit_by_pitch': 'HBP',
         'single': '1B', 'double': '2B', 'triple': '3B', 'home_run': 'HR',
         'sac_fly': 'SAC', 'sac_bunt': 'SAC', 'sac_fly_double_play': 'SAC', 'sac_bunt_double_play': 'SAC', 'catcher_interf': 'SAC'}
NO_PA = {'truncated_pa', 'caught_stealing_2b', 'caught_stealing_3b', 'caught_stealing_home', 'pickoff_1b', 'pickoff_2b', 'pickoff_3b',
         'pickoff_caught_stealing_2b', 'pickoff_caught_stealing_3b', 'pickoff_caught_stealing_home', 'stolen_base_2b', 'wild_pitch', 'passed_ball'}
TEST_SEASON = 2026
SEED = 33


# ----------------------------------------------------------------------------- snapshot
def sha256(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()


def download(out):
    out.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        run = lambda *c: subprocess.run(['git', '-c', 'gc.auto=0', *c], cwd=tmp, check=True, capture_output=True)
        run('init', '-q'); run('remote', 'add', 'origin', REPO); run('config', 'core.sparseCheckout', 'true')
        Path(tmp, '.git', 'info', 'sparse-checkout').write_text('\n'.join('data/' + f for f in SNAPSHOT) + '\n')
        run('fetch', '-q', '--depth', '1', '--filter=blob:none', 'origin', COMMIT); run('checkout', '-q', 'FETCH_HEAD')
        for f in SNAPSHOT:
            shutil.copy(Path(tmp, 'data', f), out / f)


def verify(snap):
    for f, h in SNAPSHOT.items():
        got = sha256(snap / f)
        if got != h:
            raise SystemExit(f'{f}: checksum {got} does not match the published {h}')
    return [dict(file=f, sha256=h) for f, h in SNAPSHOT.items()]


# ----------------------------------------------------------------------------- shared derivations
def derive(d):
    """Arm-side horizontal break and induced vertical break in inches, plus result flags."""
    d = d[d.pitch_type.notna() & ~d.pitch_type.isin(NOT_PITCHES) & d.release_speed.notna()].copy()
    d['velo'] = d.release_speed
    d['spin'] = d.release_spin_rate
    d['spin_k'] = d.release_spin_rate / 1000
    d['hb'] = np.where(d.p_throws == 'R', -d.pfx_x, d.pfx_x) * 12   # positive = toward the pitcher's arm side
    d['ivb'] = d.pfx_z * 12                                        # Statcast's spin-induced vertical movement
    d['code'] = d.description.map(DESC).fillna('B')
    d['swing'] = d.code.isin(SWING)
    d['whiff'] = d.code.isin(WHIFF)
    d['same'] = (d.stand == d.p_throws).astype(float)
    return d


FB_TYPES = ['FF', 'SI', 'FC']
MIN_FB = 25   # pitches of his main fastball needed before season-to-date figures are used


def _pick(ff, si, fc):
    """Main fastball: the more-used of four-seamer and sinker, or the cutter if he throws neither."""
    return np.where((ff >= si) & (ff > 0), 'FF', np.where(si > 0, 'SI', np.where(fc > 0, 'FC', '')))


def _fb_stats(src, pick):
    n = np.select([pick == t for t in FB_TYPES], [src[f'n_{t}'].to_numpy() for t in FB_TYPES], 0)
    out = {}
    for a, name in (('v', 'velo'), ('i', 'ivb'), ('h', 'hb')):
        tot = np.select([pick == t for t in FB_TYPES], [src[f'{a}_{t}'].to_numpy() for t in FB_TYPES], np.nan)
        out[name] = np.where(n > 0, tot / np.maximum(n, 1), np.nan)
    return n, out


def prior_fastballs(d):
    """The pitcher's main fastball as it was known before each game.

    Season to date once he has thrown 25 of it that season, otherwise his most recent earlier season
    with at least 25. Nothing from the game itself or from later games is used, so the gap features
    could have been computed at the time. A pitcher with neither (a debut) has no gap features until
    he reaches 25 fastballs.
    """
    keys = ['pitcher', 'season', 'game_date', 'game_pk']
    games = d[keys].drop_duplicates().sort_values(keys).reset_index(drop=True)
    f = d[d.pitch_type.isin(FB_TYPES)]
    agg = f.groupby(keys + ['pitch_type']).agg(n=('velo', 'size'), v=('velo', 'sum'), i=('ivb', 'sum'), h=('hb', 'sum')).unstack('pitch_type', fill_value=0)
    agg.columns = [f'{a}_{b}' for a, b in agg.columns]
    cols = [f'{a}_{t}' for a in 'nvih' for t in FB_TYPES]
    w = games.merge(agg.reset_index(), on=keys, how='left')
    for c in cols:
        if c not in w:
            w[c] = 0.0
    w[cols] = w[cols].fillna(0.0)
    before = w.groupby(['pitcher', 'season'])[cols].cumsum() - w[cols]
    pick_now = _pick(before.n_FF.to_numpy(), before.n_SI.to_numpy(), before.n_FC.to_numpy())
    n_now, now = _fb_stats(before, pick_now)
    tot = w.groupby(['pitcher', 'season'])[cols].sum().reset_index()
    pick_tot = _pick(tot.n_FF.to_numpy(), tot.n_SI.to_numpy(), tot.n_FC.to_numpy())
    n_tot, st = _fb_stats(tot, pick_tot)
    prev = pd.DataFrame(dict(pitcher=tot.pitcher, prev_season=tot.season, prev_type=pick_tot, prev_n=n_tot,
                             prev_velo=st['velo'], prev_ivb=st['ivb'], prev_hb=st['hb']))
    prev = prev[prev.prev_n >= MIN_FB]
    ps = w[['pitcher', 'season']].drop_duplicates()
    m = ps.merge(prev, on='pitcher')
    m = m[m.prev_season < m.season].sort_values('prev_season').groupby(['pitcher', 'season']).last().reset_index()
    w = w.merge(m, on=['pitcher', 'season'], how='left')
    use_now = n_now >= MIN_FB
    has_prev = w.prev_n.notna().to_numpy()
    w['fb_type'] = np.where(use_now, pick_now, np.where(has_prev, w.prev_type.fillna(''), ''))
    for k in ('velo', 'ivb', 'hb'):
        w[f'fb_{k}'] = np.where(use_now, now[k], np.where(has_prev, w[f'prev_{k}'], np.nan))
    w['fb_source'] = np.where(use_now, 'season to date', np.where(has_prev, 'previous season', ''))
    w.loc[w.fb_type == '', 'fb_type'] = None
    return w[keys + ['fb_type', 'fb_velo', 'fb_ivb', 'fb_hb', 'fb_source']]


def add_fb_gaps(d, prim):
    d = d.merge(prim, on=['pitcher', 'season', 'game_date', 'game_pk'], how='left')
    d['dvelo'] = d.velo - d.fb_velo
    d['divb'] = d.ivb - d.fb_ivb
    d['dhb'] = d.hb - d.fb_hb
    return d


def season_fastballs(d):
    """Each pitcher-season's main fastball over the full season, for display (not used by the model)."""
    n = d.groupby(['season', 'pitcher', 'pitch_type']).size().unstack(fill_value=0)
    for t in FB_TYPES:
        if t not in n:
            n[t] = 0
    pick = _pick(n.FF.to_numpy(), n.SI.to_numpy(), n.FC.to_numpy())
    return pd.DataFrame(dict(season=n.index.get_level_values(0), pitcher=n.index.get_level_values(1), fb_type=pick))


def derive_release(d):
    """Release and spin measures. Release side is positive toward the pitcher's arm side."""
    arm = np.where(d.p_throws == 'R', -1.0, 1.0)
    d['rel_side'] = arm * d.release_pos_x
    d['rel_z'] = d.release_pos_z
    d['ext'] = d.release_extension
    d['arm'] = d.arm_angle
    d['sax'] = d.spin_axis
    # Axis implied by the observed movement, on the same scale as spin_axis (180 = pure backspin).
    d['oax'] = (np.degrees(np.arctan2(d.pfx_z, d.pfx_x)) + 90) % 360
    d['dev'] = ((d.oax - d.sax + 180) % 360) - 180
    d['drop_in'] = 12 * d.api_break_z_with_gravity
    # Vertical approach angle at the front of the plate from the Statcast trajectory (y0 = 50 ft).
    vy = -np.sqrt(d.vy0 ** 2 - 2 * d.ay * (50 - 17 / 12))
    t = (vy - d.vy0) / d.ay
    d['vaa'] = -np.degrees(np.arctan((d.vz0 + d.az * t) / vy))
    return d


def load_savant():
    """The lab's pitchers from Savant's exports, with a start flag and the pitcher's team on each pitch."""
    man = json.loads((SAVANT / 'MANIFEST.json').read_text())
    frames = []
    for name, m in man.items():
        path = SAVANT / m['file']
        if sha256(path) != m['stored_sha256']:
            raise SystemExit(f'{path.name} does not match MANIFEST.json')
        frames.append(pd.read_csv(path, low_memory=False))
    raw = pd.concat(frames, ignore_index=True)
    raw['season'] = raw.game_year.astype(int)
    raw['team'] = np.where(raw.inning_topbot == 'Top', raw.home_team, raw.away_team)
    raw = raw.sort_values(['pitcher', 'game_date', 'game_pk', 'at_bat_number', 'pitch_number']).reset_index(drop=True)
    # A start: his first pitch of the game opened a first-inning plate appearance (0-0 count) with nobody out
    # and the bases empty, and in the top of the first it was the game's first plate appearance.
    first = raw.groupby(['pitcher', 'game_pk']).head(1)
    empty = first.on_1b.isna() & first.on_2b.isna() & first.on_3b.isna()
    fresh = (first.balls == 0) & (first.strikes == 0)
    st = (first.inning == 1) & (first.outs_when_up == 0) & empty & fresh & ((first.inning_topbot == 'Bot') | (first.at_bat_number == 1))
    starts = set(zip(first.pitcher[st], first.game_pk[st]))
    raw['started'] = [(p, g) in starts for p, g in zip(raw.pitcher, raw.game_pk)]
    return raw


def savant_crosscheck(raw):
    """Compare Savant's export with the pinned public copy, pitch by pitch, for the seasons both cover."""
    pin = pd.read_csv(DATA / 'pitches.csv.gz', low_memory=False)
    k = ['game_pk', 'at_bat_number', 'pitch_number']
    sv = raw[raw.season.isin(SEASONS)]
    pin = pin[pin.pitcher.isin(sv.pitcher.unique())]   # Morgan's later seasons are in the copy but not in his export
    m = sv.merge(pin, on=k, how='outer', suffixes=('', '_pin'), indicator=True)
    both = m[m._merge == 'both']
    extra = m[m._merge == 'left_only']
    out = dict(savant_rows=int(len(sv)), pinned_rows=int(len(pin)), matched=int(len(both)),
               only_savant=int(len(extra)), only_pinned=int((m._merge == 'right_only').sum()),
               only_savant_by_description=extra.description.value_counts().to_dict(), fields={})
    for c in ('release_speed', 'release_spin_rate', 'pfx_x', 'pfx_z', 'plate_x', 'plate_z', 'launch_speed', 'estimated_woba_using_speedangle', 'delta_run_exp'):
        a, b = both[c], both[c + '_pin']
        ok = a.notna() & b.notna()
        diff = (a[ok] - b[ok]).abs()
        out['fields'][c] = dict(max_abs_diff=round(float(diff.max()), 4), mean_abs_diff=round(float(diff.mean()), 5),
                                differ=int((diff > 1e-6).sum()), missing_mismatch=int((a.isna() != b.isna()).sum()))
    for c in ('pitch_type', 'description', 'zone', 'stand', 'balls', 'strikes'):
        a, b = both[c], both[c + '_pin']
        neq = ~((a == b) | (a.isna() & b.isna()))
        show = lambda v: None if pd.isna(v) else str(int(v)) if isinstance(v, (float, np.floating)) and float(v).is_integer() else str(v)
        out['fields'][c] = dict(differ=int(neq.sum()), examples=[dict(date=r.game_date, pitcher=r.player_name, savant=show(r[c]), pinned=show(r[c + '_pin']))
                                                                 for _, r in both[neq].head(5).iterrows()])
    st = both.started != both.started_pin
    out['starts_differ'] = int(both[st].game_pk.nunique())
    return out


def add_location(d):
    """Plate location from the batter's side: positive px_in is inside, pz_rel is 0 at the bottom of his zone and 1 at the top."""
    d['px_in'] = np.where(d.stand == 'R', -d.plate_x, d.plate_x)
    d['pz_rel'] = (d.plate_z - d.sz_bot) / (d.sz_top - d.sz_bot)
    return d


def poly2(Z, powers):
    return np.stack([np.prod(Z ** p, axis=1) for p in powers], axis=1)


def predict(model, frame):
    """Whiff probability per swing from the exported model, the same arithmetic the page uses."""
    out = np.full(len(frame), np.nan)
    for g, spec in model['groups'].items():
        idx = frame.pitch_type.isin(GROUPS[g]).to_numpy()
        if not idx.any():
            continue
        X = frame.loc[idx, spec['features']].to_numpy(float)
        Z = (X - np.array(spec['mean'])) / np.array(spec['scale'])
        eta = spec['intercept'] + poly2(Z, spec['powers']) @ np.array(spec['coef'])
        out[idx] = 1 / (1 + np.exp(-eta))
    return out


# ----------------------------------------------------------------------------- league stage
def league_stage(snap):
    files = verify(snap)
    frames = []
    for y in SEASONS:
        d = pd.read_csv(snap / f'statcast_{y}.csv.gz', usecols=COLS, low_memory=False)
        d['season'] = y
        frames.append(d)
        print('read', y, len(d))
    raw = pd.concat(frames, ignore_index=True)
    # Starter of each team in each game: the pitcher who faced the first batter of his side's first defensive half-inning.
    first = raw[raw.inning == 1].sort_values(['game_pk', 'inning_topbot', 'at_bat_number', 'pitch_number'])
    starts = first.groupby(['game_pk', 'inning_topbot']).pitcher.first().reset_index()
    starts = set(zip(starts.game_pk, starts.pitcher))
    d = add_location(derive(raw))
    d = add_fb_gaps(d, prior_fastballs(d))
    ids = {p['id'] for p in PITCHERS}

    # 1. Target pitchers' pitches, including the pitches Statcast left unclassified, so the counts stay complete.
    tgt = raw[raw.pitcher.isin(ids)].copy()
    tgt['started'] = [(g, p) in starts for g, p in zip(tgt.game_pk, tgt.pitcher)]
    tgt.to_csv(DATA / 'pitches.csv.gz', index=False, compression={'method': 'gzip', 'mtime': 0})

    # 2. Pitcher-level means for every pitcher, pitch type and season (percentiles and pitch-pair gaps).
    g = d.groupby(['season', 'p_throws', 'pitcher', 'pitch_type'])
    ptab = g.agg(n=('velo', 'size'), velo=('velo', 'mean'), ivb=('ivb', 'mean'), hb=('hb', 'mean'), spin=('spin', 'mean'),
                 swings=('swing', 'sum'), whiffs=('whiff', 'sum')).reset_index()
    ptab = ptab.round({'velo': 3, 'ivb': 3, 'hb': 3, 'spin': 1})
    ptab.to_csv(DATA / 'league_pitcher_types.csv.gz', index=False, compression={'method': 'gzip', 'mtime': 0})

    # 3. League rates by season, hand and pitch type (pitch-weighted), for context in the results tables.
    d['inzone'] = d.zone.between(1, 9); d['outzone'] = d.zone.between(11, 14)
    d['chase'] = d.outzone & d.swing; d['called'] = d.code == 'C'
    d['bip'] = d.code == 'X'
    d['ev_ok'] = d.bip & d.launch_speed.notna(); d['hard'] = d.ev_ok & (d.launch_speed >= 95)
    d['xw_ok'] = d.bip & d.estimated_woba_using_speedangle.notna()
    d['xw'] = np.where(d.xw_ok, d.estimated_woba_using_speedangle, 0.0)
    d['rv'] = -d.delta_run_exp.fillna(0)
    rates = d.groupby(['season', 'p_throws', 'pitch_type']).agg(
        n=('velo', 'size'), swings=('swing', 'sum'), whiffs=('whiff', 'sum'), called=('called', 'sum'),
        inzone=('inzone', 'sum'), outzone=('outzone', 'sum'), chase=('chase', 'sum'), bip=('bip', 'sum'),
        ev_n=('ev_ok', 'sum'), hard=('hard', 'sum'), xw_n=('xw_ok', 'sum'), xw_sum=('xw', 'sum'), rv_sum=('rv', 'sum'),
        velo=('velo', 'mean'), ivb=('ivb', 'mean'), hb=('hb', 'mean'), spin=('spin', 'mean')).reset_index()

    # 4. Movement envelopes: the smallest regions holding 50% and 90% of each league pitch type's pitches.
    need = set()
    tv = d[d.pitcher.isin(ids)].groupby(['season', 'p_throws', 'pitch_type']).size()
    for (s, h, t), n in tv.items():
        if n >= 10:
            need.add((s, h, t))
    env = {f'{s}-{h}-{t}': envelope(d[(d.season == s) & (d.p_throws == h) & (d.pitch_type == t)]) for s, h, t in sorted(need)}

    # 5. Whiff models. The location model also scores the lab's pitchers from Savant's exports.
    score = derive(load_savant())
    score = add_fb_gaps(add_location(score), prior_fastballs(score))
    model, loc_pred = fit_model(d, score)
    loc_pred.to_csv(DATA / 'location_model_predictions.csv.gz', index=False, compression={'method': 'gzip', 'mtime': 0})
    league = dict(built=date.today().isoformat(), snapshot=dict(repo=REPO, commit=COMMIT, files=files),
                  league_pitches={str(y): int((d.season == y).sum()) for y in SEASONS},
                  league_pitchers={str(y): int(d[d.season == y].pitcher.nunique()) for y in SEASONS},
                  rates=rates.round(4).to_dict('records'), env=env, model=model)
    (DATA / 'league.json').write_text(json.dumps(league, separators=(',', ':'), allow_nan=False))
    print('league stage done')


def envelope(sub):
    import contourpy
    from scipy.ndimage import gaussian_filter
    x, y = sub.hb.to_numpy(), sub.ivb.to_numpy()
    ok = np.isfinite(x) & np.isfinite(y)
    x, y = x[ok], y[ok]
    edges = np.arange(-30, 30.01, 0.5)
    H, _, _ = np.histogram2d(x, y, bins=[edges, edges])
    H = gaussian_filter(H, 1.6)
    H = H / H.sum()
    flat = np.sort(H.ravel())[::-1]
    cum = np.cumsum(flat)
    centers = (edges[:-1] + edges[1:]) / 2
    gen = contourpy.contour_generator(centers, centers, H.T)
    out = dict(n=int(len(x)), mean=[round(float(x.mean()), 2), round(float(y.mean()), 2)])
    for share in (50, 90):
        level = flat[np.searchsorted(cum, share / 100)]
        lines = [l[::2] if len(l) > 80 else l for l in gen.lines(level) if len(l) >= 6]
        out[f'p{share}'] = [[[round(float(a), 1), round(float(b), 1)] for a, b in l] for l in lines]
    return out


LOC = ['px_in', 'pz_rel']
FOLDS = 5
MIN_PP = 50   # swings needed for a pitcher's pitch type in the pitcher-level tests


def _ll(y, p):
    p = np.clip(p, 1e-6, 1 - 1e-6)
    return -(y * np.log(p) + (1 - y) * np.log(1 - p))


def _boot(diff, pid, rng, n=1000):
    """95% interval for a mean per-swing difference, resampling pitchers."""
    uniq, inv = np.unique(pid, return_inverse=True)
    tot, cnt = np.bincount(inv, weights=diff), np.bincount(inv)
    b = [tot[k].sum() / cnt[k].sum() for k in (rng.integers(0, len(uniq), len(uniq)) for _ in range(n))]
    lo, hi = np.percentile(b, [2.5, 97.5])
    return round(float(lo), 5), round(float(hi), 5)


def _calibration(y, p):
    """Expected calibration error over ten equal-size bins, and the slope and intercept of a logistic recalibration."""
    from sklearn.linear_model import LogisticRegression
    dec = pd.qcut(p, 10, labels=False, duplicates='drop')
    ece = sum((dec == k).mean() * abs(p[dec == k].mean() - y[dec == k].mean()) for k in set(dec))
    z = np.log(np.clip(p, 1e-6, 1 - 1e-6) / (1 - np.clip(p, 1e-6, 1 - 1e-6))).reshape(-1, 1)
    r = LogisticRegression(penalty=None, max_iter=1000).fit(z, y)
    bins = [[round(float(p[dec == k].mean()), 4), round(float(y[dec == k].mean()), 4), int((dec == k).sum())] for k in sorted(set(dec))]
    return round(float(ece), 5), round(float(r.coef_[0][0]), 3), round(float(r.intercept_[0]), 3), bins


class _Shape:
    """Logistic regression on standardized second-degree terms of the shape features."""
    def __init__(self, X, y):
        from sklearn.linear_model import LogisticRegression
        from sklearn.preprocessing import PolynomialFeatures
        self.mean, self.scale = X.mean(0), X.std(0)
        self.pf = PolynomialFeatures(2, include_bias=False).fit(X[:5])
        self.lr = LogisticRegression(C=1.0, max_iter=4000).fit(self.pf.transform((X - self.mean) / self.scale), y)

    def __call__(self, X):
        return self.lr.predict_proba(self.pf.transform((X - self.mean) / self.scale))[:, 1]


def _trees(X, y):
    from sklearn.ensemble import HistGradientBoostingClassifier
    return HistGradientBoostingClassifier(max_iter=300, learning_rate=0.08, random_state=SEED).fit(X, y)


def _wcorr(a, b, w):
    a, b, w = map(np.asarray, (a, b, w))
    ma, mb = np.average(a, weights=w), np.average(b, weights=w)
    return float(np.average((a - ma) * (b - mb), weights=w) / np.sqrt(np.average((a - ma) ** 2, weights=w) * np.average((b - mb) ** 2, weights=w)))


def fit_model(d, score):
    """Fit and test the whiff models.

    Shape model: one logistic regression per pitch group, fit on 2024-25 swings, tested on 2026 swings.
    It also runs in the page. Checks on it: calibration, pitchers new in 2026, a five-fold holdout by pitcher,
    and pitcher-level accuracy. Location model: boosted trees on shape plus plate location, the same split,
    used to show how much of a pitch's whiff rate comes from where it was thrown.
    """
    from sklearn.metrics import roc_auc_score
    sw = d[d.swing & d.pitch_type.isin(GROUP_OF)].copy()
    sw['group'] = sw.pitch_type.map(GROUP_OF)
    sw['y'] = sw.whiff.astype(int)
    rng = np.random.default_rng(SEED)
    pitchers = np.unique(sw.pitcher)
    fold_of = dict(zip(rng.permutation(pitchers), np.arange(len(pitchers)) % FOLDS))
    spec, evals, calib, preds, pp_all, y2y_all = {}, {}, {}, [], [], []
    for g, feats in FEATURES.items():
        s = sw[sw.group == g].dropna(subset=feats)
        tr, te = s[s.season < TEST_SEASON], s[s.season == TEST_SEASON]
        X, Xt, y = tr[feats].to_numpy(float), te[feats].to_numpy(float), te.y.to_numpy()
        shape = _Shape(X, tr.y.to_numpy())
        p = shape(Xt)
        base_rate = tr.groupby('pitch_type').y.mean()
        b = te.pitch_type.map(base_rate).fillna(tr.y.mean()).to_numpy()
        q = _trees(X, tr.y.to_numpy()).predict_proba(Xt)[:, 1]
        lm, lb, lg = _ll(y, p), _ll(y, b), _ll(y, q)
        pid = te.pitcher.to_numpy()
        lo, hi = _boot(lb - lm, pid, rng)
        ece, slope, icpt, bins = _calibration(y, p)
        calib[g] = bins
        e = dict(name=GROUP_NAMES[g], train_swings=int(len(tr)), test_swings=int(len(te)), test_pitchers=int(len(np.unique(pid))),
                 test_whiff=round(float(y.mean()), 4),
                 logloss_model=round(float(lm.mean()), 5), logloss_type_avg=round(float(lb.mean()), 5), logloss_gbm=round(float(lg.mean()), 5),
                 brier_model=round(float(((p - y) ** 2).mean()), 5), brier_type_avg=round(float(((b - y) ** 2).mean()), 5),
                 auc_model=round(float(roc_auc_score(y, p)), 4), auc_type_avg=round(float(roc_auc_score(y, b)), 4), auc_gbm=round(float(roc_auc_score(y, q)), 4),
                 gain=round(float((lb - lm).mean()), 5), gain_lo=lo, gain_hi=hi, ece=ece, cal_slope=slope, cal_intercept=icpt)

        # Pitchers who threw no 2024-25 pitch of this group: the model has never seen them.
        new = ~np.isin(pid, tr.pitcher.unique())
        if new.sum() >= 200:
            nlo, nhi = _boot((lb - lm)[new], pid[new], rng)
            e['new_pitchers'] = dict(pitchers=int(len(np.unique(pid[new]))), swings=int(new.sum()), whiff=round(float(y[new].mean()), 4),
                                     logloss_model=round(float(lm[new].mean()), 5), logloss_type_avg=round(float(lb[new].mean()), 5),
                                     gain=round(float((lb - lm)[new].mean()), 5), gain_lo=nlo, gain_hi=nhi)

        # Five-fold holdout by pitcher: fit on 2024-25 swings of four fifths of pitchers, test on the other fifth's 2026 swings.
        ph, bh = np.full(len(te), np.nan), np.full(len(te), np.nan)
        tr_fold, te_fold = tr.pitcher.map(fold_of).to_numpy(), te.pitcher.map(fold_of).to_numpy()
        for k in range(FOLDS):
            keep, idx = tr_fold != k, te_fold == k
            m_k = _Shape(X[keep], tr.y.to_numpy()[keep])
            ph[idx] = m_k(Xt[idx])
            br = tr[keep].groupby('pitch_type').y.mean()
            bh[idx] = te[idx].pitch_type.map(br).fillna(tr.y.to_numpy()[keep].mean()).to_numpy()
        lmh, lbh = _ll(y, ph), _ll(y, bh)
        hlo, hhi = _boot(lbh - lmh, pid, rng)
        e['pitcher_holdout'] = dict(folds=FOLDS, logloss_model=round(float(lmh.mean()), 5), logloss_type_avg=round(float(lbh.mean()), 5),
                                    auc_model=round(float(roc_auc_score(y, ph)), 4), gain=round(float((lbh - lmh).mean()), 5), gain_lo=hlo, gain_hi=hhi)

        # Location model on the swings that have a plate location.
        lf = feats + LOC
        trl, tel = tr.dropna(subset=LOC), te.dropna(subset=LOC)
        trees_loc = _trees(trl[lf].to_numpy(float), trl.y.to_numpy())
        ql = trees_loc.predict_proba(tel[lf].to_numpy(float))[:, 1]
        yl, pl_shape = tel.y.to_numpy(), shape(tel[feats].to_numpy(float))
        lql, lsl = _ll(yl, ql), _ll(yl, pl_shape)
        llo, lhi = _boot(lsl - lql, tel.pitcher.to_numpy(), rng)
        lece, lslope, licpt, _ = _calibration(yl, ql)
        e['location'] = dict(test_swings=int(len(tel)), logloss_location=round(float(lql.mean()), 5), logloss_shape=round(float(lsl.mean()), 5),
                             auc_location=round(float(roc_auc_score(yl, ql)), 4), gain_over_shape=round(float((lsl - lql).mean()), 5),
                             gain_lo=llo, gain_hi=lhi, ece=lece, cal_slope=lslope)

        # Pitcher level: each 2026 pitcher's pitch type with 50+ swings, actual rate against each estimate.
        t2 = tel.assign(p_shape=pl_shape, p_loc=ql, p_avg=tel.pitch_type.map(base_rate).fillna(tr.y.mean()))
        pp = t2.groupby(['pitcher', 'pitch_type']).agg(n=('y', 'size'), actual=('y', 'mean'), shape=('p_shape', 'mean'), loc=('p_loc', 'mean'), avg=('p_avg', 'mean')).reset_index()
        pp = pp[pp.n >= MIN_PP].assign(group=g)
        pp_all.append(pp)
        e['pitcher_level'] = dict(pitch_types=int(len(pp)), **{f'mae_{k}': round(float(100 * np.average((pp[k] - pp.actual).abs(), weights=pp.n)), 2) for k in ('avg', 'shape', 'loc')},
                                  **{f'r_{k}': round(_wcorr(pp[k], pp.actual, pp.n), 3) for k in ('shape', 'loc')})

        # Year to year: fit on 2024 only, score 2025, compare with 2026.
        t24, t25 = s[s.season == 2024], s[s.season == 2025]
        sh24 = _Shape(t24[feats].to_numpy(float), t24.y.to_numpy())
        t25l, t24l = t25.dropna(subset=LOC), t24.dropna(subset=LOC)
        lo24 = _trees(t24l[lf].to_numpy(float), t24l.y.to_numpy())
        a25 = t25l.assign(p_shape=sh24(t25l[feats].to_numpy(float)), p_loc=lo24.predict_proba(t25l[lf].to_numpy(float))[:, 1])
        x25 = a25.groupby(['pitcher', 'pitch_type']).agg(n25=('y', 'size'), actual25=('y', 'mean'), shape25=('p_shape', 'mean'), loc25=('p_loc', 'mean')).reset_index()
        x26 = tel.groupby(['pitcher', 'pitch_type']).agg(n26=('y', 'size'), actual26=('y', 'mean')).reset_index()
        yy = x25.merge(x26, on=['pitcher', 'pitch_type'])
        yy = yy[(yy.n25 >= MIN_PP) & (yy.n26 >= MIN_PP)].assign(group=g)
        y2y_all.append(yy)

        # Location-model whiff chances for the lab's pitchers.
        mine = score[score.swing & score.pitch_type.isin(GROUPS[g])].dropna(subset=lf)
        preds.append(pd.DataFrame(dict(game_pk=mine.game_pk, at_bat_number=mine.at_bat_number, pitch_number=mine.pitch_number,
                                       p_loc=np.round(trees_loc.predict_proba(mine[lf].to_numpy(float))[:, 1], 4))))

        spec[g] = dict(features=feats, mean=[round(float(v), 6) for v in shape.mean], scale=[round(float(v), 6) for v in shape.scale],
                       powers=shape.pf.powers_.tolist(), coef=[round(float(v), 6) for v in shape.lr.coef_[0]], intercept=round(float(shape.lr.intercept_[0]), 6),
                       type_rate={k: round(float(v), 4) for k, v in base_rate.items()},
                       q01={f: round(float(np.percentile(X[:, i], 1)), 2) for i, f in enumerate(feats)},
                       q99={f: round(float(np.percentile(X[:, i], 99)), 2) for i, f in enumerate(feats)})
        evals[g] = e
        print(g, json.dumps(e))

    pp = pd.concat(pp_all)
    yy = pd.concat(y2y_all)
    pitcher_level = dict(min_swings=MIN_PP, pitch_types=int(len(pp)),
                         **{f'mae_{k}': round(float(100 * np.average((pp[k] - pp.actual).abs(), weights=pp.n)), 2) for k in ('avg', 'shape', 'loc')},
                         **{f'r_{k}': round(_wcorr(pp[k], pp.actual, pp.n), 3) for k in ('avg', 'shape', 'loc')})
    yy['avg'] = yy.pitch_type.map(sw[sw.season == 2025].groupby('pitch_type').y.mean())
    year_to_year = dict(min_swings=MIN_PP, pitch_types=int(len(yy)), fit='2024', scored='2025', compared='2026',
                        **{f'mae_{k}': round(float(100 * np.average((yy[c] - yy.actual26).abs(), weights=yy.n26)), 2)
                           for k, c in (('avg', 'avg'), ('actual', 'actual25'), ('shape', 'shape25'), ('loc', 'loc25'))},
                        **{f'r_{k}': round(_wcorr(yy[c], yy.actual26, yy.n26), 3) for k, c in (('actual', 'actual25'), ('shape', 'shape25'), ('loc', 'loc25'))})
    print('pitcher level', pitcher_level)
    print('year to year', year_to_year)
    model = dict(train_seasons=[y for y in SEASONS if y < TEST_SEASON], test_season=TEST_SEASON, seed=SEED,
                 fastball_rule=f'season to date once he has thrown {MIN_FB} of his main fastball, otherwise his most recent earlier season with {MIN_FB}',
                 groups=spec, eval=evals, calibration=calib, pitcher_level=pitcher_level, year_to_year=year_to_year)
    return model, pd.concat(preds, ignore_index=True)


# ----------------------------------------------------------------------------- page stage
def load_pitches():
    raw = pd.read_csv(DATA / 'pitches.csv.gz', low_memory=False)
    return raw


def pct_rank(values, x):
    v = np.asarray(values, float)
    v = v[np.isfinite(v)]
    if not len(v) or not np.isfinite(x):
        return None
    return round(100 * ((v < x).sum() + 0.5 * (v == x).sum()) / len(v))


def quantiles(v):
    v = np.asarray(v, float)
    v = v[np.isfinite(v)]
    return [round(float(q), 2) for q in np.quantile(v, np.linspace(0.025, 0.975, 39))] if len(v) >= 10 else []


def wilson(k, n, z=1.96):
    if not n:
        return [None, None]
    p = k / n
    den = 1 + z * z / n
    c = (p + z * z / (2 * n)) / den
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return [round(100 * (c - h), 1), round(100 * (c + h), 1)]


def summarize(d):
    """Per pitch type outcomes for one pitcher-season (or any subset), shared by the CSV and the tests."""
    rows = []
    tot = len(d)
    for t, s in d.groupby('pitch_type'):
        sw, wh = s.swing.sum(), s.whiff.sum()
        inz, outz = s.zone.between(1, 9), s.zone.between(11, 14)
        bip = s[s.code == 'X']
        two = s[s.strikes == 2]
        rows.append(dict(pitch_type=t, pitch=NAMES.get(t, t), n=len(s), usage=round(100 * len(s) / tot, 1),
                         velo=round(s.velo.mean(), 1), top=round(s.velo.max(), 1), spin=round(s.spin.mean()) if s.spin.notna().any() else None,
                         ivb=round(s.ivb.mean(), 1), hb=round(s.hb.mean(), 1),
                         zone=round(100 * inz.mean(), 1), chase=round(100 * (s.swing & outz).sum() / outz.sum(), 1) if outz.any() else None,
                         whiff=round(100 * wh / sw, 1) if sw else None, clean=round(100 * (s.code == 'S').sum() / sw, 1) if sw else None,
                         csw=round(100 * ((s.code == 'C') | s.whiff).mean(), 1),
                         putaway=round(100 * (two.event == 'K').sum() / len(two), 1) if len(two) else None,
                         bip=len(bip), xwoba=round(bip.estimated_woba_using_speedangle.mean(), 3) if bip.estimated_woba_using_speedangle.notna().any() else None,
                         hard=round(100 * (bip.launch_speed >= 95).sum() / bip.launch_speed.notna().sum(), 1) if bip.launch_speed.notna().any() else None,
                         rv100=round(-100 * s.delta_run_exp.fillna(0).sum() / len(s), 2)))
    return sorted(rows, key=lambda r: -r['n'])


def page_stage():
    league = json.loads((DATA / 'league.json').read_text())
    refs = json.loads((DATA / 'references.json').read_text())
    ptab = pd.read_csv(DATA / 'league_pitcher_types.csv.gz')
    raw = load_savant()
    auto = raw.description.astype(str).str.startswith('automatic_')
    unclassified = raw[(raw.pitch_type.isna() | raw.pitch_type.isin(NOT_PITCHES)) & ~auto]
    automatic = raw[auto]
    d = derive_release(derive(raw))
    d['event'] = d.events.map(EVENT).where(d.events.notna() & ~d.events.isin(NO_PA), None)
    d.loc[d.events.notna() & ~d.events.isin(NO_PA) & d.event.isna(), 'event'] = 'OUT'
    d = add_fb_gaps(add_location(d), prior_fastballs(d))
    d['p_whiff'] = predict(league['model'], d)
    loc = pd.read_csv(DATA / 'location_model_predictions.csv.gz')
    d = d.merge(loc, on=['game_pk', 'at_bat_number', 'pitch_number'], how='left')
    rates = pd.DataFrame(league['rates'])
    transitions = pd.read_csv(ROOT / 'data' / 'transitions.csv').set_index('id')

    seasons, pitchers, csv_rows = {}, [], []
    for p in PITCHERS:
        mine = d[d.pitcher == p['id']]
        pseasons = []
        team = {}
        for y in LAB_SEASONS:
            s = mine[mine.season == y].sort_values(['game_date', 'game_pk', 'at_bat_number', 'pitch_number'])
            if len(s) < 100:
                continue
            key = f"{p['key']}-{y}"
            hand = s.p_throws.iloc[0]
            pseasons.append(y)
            team[y] = '/'.join(dict.fromkeys(s.team))
            pa_all = raw[(raw.pitcher == p['id']) & (raw.season == y)]
            seasons[key] = season_payload(p, y, hand, s, ptab, rates, league, unclassified, automatic, pa_all)
            for r in summarize(s):
                csv_rows.append(dict(pitcher=p['name'], mlbam_id=p['id'], season=y, throws=hand, team=team[y], **r))
        pitchers.append(dict(key=p['key'], id=p['id'], name=p['name'], group=p['group'], hand=mine.p_throws.iloc[0],
                             seasons=pseasons, teams={str(k): v for k, v in team.items()}))

    trans = transition_payload(d, transitions)
    checks = run_checks(raw, d, refs)
    checks['savant'] = savant_crosscheck(raw)
    checks['savant']['manifest'] = json.loads((SAVANT / 'MANIFEST.json').read_text())
    # Games and starts from Savant against the Lahman totals the 3.2 study used.
    checks['study_games'] = []
    for t in trans:
        row = transitions.loc[t['study']]
        for y, g, gs in ((t['before'], row.a_G, row.a_GS), (t['after'], row.b_G, row.b_GS)):
            sv = t['seasons'].get(str(y))
            checks['study_games'].append(dict(pitcher=t['name'], season=y, games_lahman=int(g), starts_lahman=int(gs),
                                              games_savant=sv['games'] if sv else None, starts_savant=sv['starts'] if sv else None,
                                              passed=bool(sv and sv['games'] == g and sv['starts'] == gs)))
    platform = json.loads((DATA / 'profile_audit.json').read_text())
    payload = dict(version='3.3.1', built=league['built'], snapshot=league['snapshot'], league_pitches=league['league_pitches'],
                   league_pitchers=league['league_pitchers'], names=NAMES, order=ORDER, groups=GROUP_OF,
                   pitchers=pitchers, seasons=seasons, env=league['env'],
                   model={k: league['model'][k] for k in ('groups', 'eval', 'calibration', 'train_seasons', 'test_season', 'fastball_rule', 'pitcher_level', 'year_to_year')},
                   transitions=trans, checks=checks, platform=platform,
                   sources=refs['sources'], notes=refs['notes'])
    pd.DataFrame(csv_rows).to_csv(DATA / 'arsenal_summary.csv', index=False)
    (DATA / 'checks.json').write_text(json.dumps(checks, indent=1, ensure_ascii=False))
    return payload


def release_payload(s, types):
    """Release point, extension, arm angle, approach angle and spin axis by pitch type, with consistency."""
    def circ(a):
        a = np.radians(a.dropna())
        if not len(a):
            return None, None
        c, sn = np.cos(a).mean(), np.sin(a).mean()
        r = math.hypot(c, sn)
        return round(float(np.degrees(np.arctan2(sn, c)) % 360), 1), round(float(np.degrees(np.sqrt(-2 * np.log(max(r, 1e-9))))), 1)
    shown = [r['pitch_type'] for r in types if r['n'] >= 10]
    fb = next((t for t in shown if t in ('FF', 'SI')), next((t for t in shown if t == 'FC'), None))
    rows = {}
    for t in shown:
        x = s[s.pitch_type == t]
        sax, sax_sd = circ(x.sax)
        oax, _ = circ(x.oax)
        rows[t] = dict(n=int(len(x)), side=round(float(x.rel_side.mean()), 2), height=round(float(x.rel_z.mean()), 2),
                       ext=round(float(x.ext.mean()), 2), arm=round(float(x.arm.mean()), 1) if x.arm.notna().any() else None,
                       vaa=round(float(x.vaa.mean()), 2), drop=round(float(x.drop_in.mean()), 1), eff=round(float(x.effective_speed.mean()), 1) if x.effective_speed.notna().any() else None,
                       sax=sax, oax=oax, dev=round(float(((oax - sax + 180) % 360) - 180), 1) if sax is not None and oax is not None else None,
                       sd_side=round(12 * float(x.rel_side.std()), 1), sd_height=round(12 * float(x.rel_z.std()), 1), sd_ext=round(12 * float(x.ext.std()), 1),
                       sd_velo=round(float(x.velo.std()), 2), sd_ivb=round(float(x.ivb.std()), 2), sd_hb=round(float(x.hb.std()), 2), sd_sax=sax_sd)
    if fb:
        for t, r in rows.items():
            r['sep_fb'] = None if t == fb else round(12 * math.hypot(r['side'] - rows[fb]['side'], r['height'] - rows[fb]['height']), 1)
    games = []
    for gp, g in s.groupby('game_pk', sort=False):
        f = g[g.pitch_type == fb] if fb else g
        mn = lambda v, k: round(float(v.mean()), k) if v.notna().any() else None   # a game can lack a measurement
        games.append([g.game_date.iloc[0], mn(g.rel_z, 3), mn(g.rel_side, 3), mn(g.ext, 3), mn(g.arm, 2),
                      mn(f.rel_z, 3) if len(f) else None, mn(f.ext, 3) if len(f) else None, mn(f.vaa, 3) if len(f) else None])
    return dict(fb=fb, types=rows, games=games,
                all=dict(side=round(float(s.rel_side.mean()), 2), height=round(float(s.rel_z.mean()), 2), ext=round(float(s.ext.mean()), 2),
                         arm=round(float(s.arm.mean()), 1) if s.arm.notna().any() else None))


def season_payload(p, y, hand, s, ptab, rates, league, unclassified, automatic, pa_all):
    types = [r for r in summarize(s)]
    shown = [r['pitch_type'] for r in types if r['n'] >= 10]
    lg = ptab[(ptab.season == y) & (ptab.p_throws == hand)]
    pct, quant, ctx = {}, {}, {}
    for t in shown:
        mine = s[s.pitch_type == t]
        pool = lg[(lg.pitch_type == t) & (lg.n >= 100)]
        poolw = pool[pool.swings >= 30]
        me = dict(velo=mine.velo.mean(), ivb=mine.ivb.mean(), hb=mine.hb.mean(), spin=mine.spin.mean(),
                  whiff=100 * mine.whiff.sum() / max(1, mine.swing.sum()))
        pct[t] = dict(n_pitchers=int(len(pool)), **{m: pct_rank(pool[m], me[m]) for m in ('velo', 'ivb', 'hb', 'spin')},
                      whiff=pct_rank(100 * poolw.whiffs / poolw.swings, me['whiff']) if mine.swing.sum() >= 30 else None)
        quant[t] = dict(velo=quantiles(pool.velo), ivb=quantiles(pool.ivb), hb=quantiles(pool.hb), spin=quantiles(pool.spin),
                        whiff=quantiles(100 * poolw.whiffs / poolw.swings))
        r = rates[(rates.season == y) & (rates.p_throws == hand) & (rates.pitch_type == t)]
        if len(r):
            r = r.iloc[0]
            ctx[t] = dict(whiff=round(100 * r.whiffs / r.swings, 1), zone=round(100 * r.inzone / r.n, 1), chase=round(100 * r.chase / r.outzone, 1),
                          csw=None, xwoba=round(r.xw_sum / r.xw_n, 3) if r.xw_n else None, hard=round(100 * r.hard / r.ev_n, 1) if r.ev_n else None,
                          rv100=round(100 * r.rv_sum / r.n, 2), velo=round(r.velo, 1), ivb=round(r.ivb, 1), hb=round(r.hb, 1), spin=round(r.spin))
    # Pitch pairs: every two pitch types with 25+ pitches, against league pitchers who throw both 50+ times.
    pairs = []
    big = [t for t in shown if (s.pitch_type == t).sum() >= 25]
    means = {t: s[s.pitch_type == t][['velo', 'ivb', 'hb']].mean() for t in big}
    lgw = lg[lg.n >= 50].pivot_table(index='pitcher', columns='pitch_type', values=['velo', 'ivb', 'hb'])
    if lgw.empty:   # no league baseline for this season
        lgw = pd.DataFrame(columns=pd.MultiIndex.from_product([['velo', 'ivb', 'hb'], ['FF']]))
    for i, a in enumerate(big):
        for b in big[i + 1:]:
            gap = means[b] - means[a]
            sep = math.hypot(gap.ivb, gap.hb)
            have = [c for c in (a, b) if c in lgw['velo'].columns]
            pool = lgw.dropna(subset=[('velo', a), ('velo', b)]) if len(have) == 2 else lgw.iloc[0:0]
            if len(pool):
                dv = (pool['velo'][b] - pool['velo'][a]).to_numpy(); di = (pool['ivb'][b] - pool['ivb'][a]).to_numpy(); dh = (pool['hb'][b] - pool['hb'][a]).to_numpy()
                ls = np.hypot(di, dh)
            else:
                dv = di = dh = ls = np.array([])
            pairs.append(dict(a=a, b=b, dvelo=round(gap.velo, 1), divb=round(gap.ivb, 1), dhb=round(gap.hb, 1), sep=round(sep, 1),
                              n_pitchers=int(len(pool)), pct_sep=pct_rank(ls, sep), pct_dvelo=pct_rank(np.abs(dv), abs(gap.velo)),
                              med_sep=round(float(np.median(ls)), 1) if len(ls) else None, med_dvelo=round(float(np.median(dv)), 1) if len(dv) else None,
                              med_divb=round(float(np.median(di)), 1) if len(di) else None, med_dhb=round(float(np.median(dh)), 1) if len(dh) else None))
    # Model: expected whiffs per swing from shape alone, against what happened.
    mdl = {}
    for t in shown:
        sw = s[(s.pitch_type == t) & s.swing & s.p_whiff.notna()]
        if len(sw) >= 15:
            k = int(sw.whiff.sum())
            wl = sw[sw.p_loc.notna()]
            mdl[t] = dict(swings=int(len(sw)), actual=round(100 * k / len(sw), 1), expected=round(100 * sw.p_whiff.mean(), 1),
                          expected_loc=round(100 * wl.p_loc.mean(), 1) if len(wl) else None, swings_loc=int(len(wl)),
                          actual_loc=round(100 * wl.whiff.mean(), 1) if len(wl) else None,
                          fb_source=sw.fb_source.value_counts().to_dict() if t not in ('FF', 'SI') else None,
                          ci=wilson(k, len(sw)), in_training=y < TEST_SEASON,
                          same_share=round(float(s[s.pitch_type == t].same.mean()), 3),
                          shape={f: round(float(s[s.pitch_type == t][f].mean()), 3) for f in FEATURES[GROUP_OF[t]] if f != 'same'} if t in GROUP_OF else None)
    # Games.
    games = []
    for gp, gdf in s.groupby('game_pk', sort=False):
        row = dict(date=gdf.game_date.iloc[0], started=bool(gdf.started.iloc[0]), n=len(gdf), types={})
        for t, tdf in gdf.groupby('pitch_type'):
            row['types'][t] = [len(tdf), round(tdf.velo.mean(), 1), round(tdf.velo.max(), 1), round(tdf.ivb.mean(), 1), round(tdf.hb.mean(), 1)]
        games.append(row)
    # Pitch-level columns for the charts (integers keep the file small).
    dates = sorted(s.game_date.unique())
    di = {x: i for i, x in enumerate(dates)}
    tcode = {t: i for i, t in enumerate(ORDER)}
    col = lambda v, k: [None if pd.isna(x) else int(round(x * k)) for x in v]
    pitches = dict(t=[tcode[x] for x in s.pitch_type], d=[di[x] for x in s.game_date], b=s.balls.astype(int).tolist(),
                   s=s.strikes.astype(int).tolist(), side=''.join(s.stand), code=''.join(s.code),
                   ev=[x if isinstance(x, str) else '' for x in s.event], z=[None if pd.isna(x) else int(x) for x in s.zone],
                   v=col(s.velo, 10), spin=col(s.spin, 1), ivb=col(s.ivb, 100), hb=col(s.hb, 100), px=col(s.plate_x, 100), pz=col(s.plate_z, 100),
                   ls=col(s.launch_speed, 10), xw=col(s.estimated_woba_using_speedangle, 1000), rv=col(-s.delta_run_exp, 1000),
                   pw=col(s.p_whiff, 1000), pl=col(s.p_loc, 1000), inn=s.inning.astype(int).tolist(),
                   rx=col(s.rel_side, 100), rz=col(s.rel_z, 100), ext=col(s.ext, 100), arm=col(s.arm, 10), vaa=col(s.vaa, 100), sax=col(s.sax, 1))
    unc = unclassified[(unclassified.pitcher == p['id']) & (unclassified.season == y)]
    # Plate appearances include intentional walks and other automatic results, which have no pitch.
    ev = pa_all.events.where(pa_all.events.notna() & ~pa_all.events.isin(NO_PA))
    pa_rows = pd.DataFrame(dict(event=ev.dropna().map(EVENT).fillna('OUT')))
    auto = automatic[(automatic.pitcher == p['id']) & (automatic.season == y)]
    tot = dict(pitches=int(len(s)), unclassified=int(len(unc)), automatic=int(len(auto)), ibb=int((pa_all.events == 'intent_walk').sum()),
               games=int(s.game_pk.nunique()), starts=int(s.groupby('game_pk').started.first().sum()),
               pa=int(len(pa_rows)), k=int((pa_rows.event == 'K').sum()), bb=int((pa_rows.event == 'BB').sum()), hbp=int((pa_rows.event == 'HBP').sum()),
               hr=int((pa_rows.event == 'HR').sum()), swings=int(s.swing.sum()), whiffs=int(s.whiff.sum()),
               sz_top=round(float(s.sz_top.mean()), 2), sz_bot=round(float(s.sz_bot.mean()), 2),
               fb=next((r['pitch_type'] for r in types if r['pitch_type'] in ('FF', 'SI')), None))
    return dict(key=f"{p['key']}-{y}", pitcher=p['key'], season=y, hand=hand, team='/'.join(dict.fromkeys(s.team)), league_ok=y in SEASONS,
                totals=tot, arsenal=types, shown=shown, pct=pct, quant=quant, league=ctx, pairs=pairs, model=mdl, games=games, dates=dates,
                pitches=pitches, release=release_payload(s, types))


def transition_payload(d, transitions):
    out = []
    for p in PITCHERS:
        if not p.get('study'):
            continue
        t = transitions.loc[p['study']]
        after = int(t.year)
        rows = {}
        for y in LAB_SEASONS:
            if y < after - 1:
                continue
            s = d[(d.pitcher == p['id']) & (d.season == y)]
            if len(s) < 100:
                continue
            types = summarize(s)
            games = s.groupby('game_pk').started.first()
            rows[str(y)] = dict(pitches=int(len(s)), games=int(len(games)), starts=int(games.sum()),
                                per_game=round(len(s) / len(games), 1), whiff=round(100 * s.whiff.sum() / s.swing.sum(), 1),
                                csw=round(100 * ((s.code == 'C') | s.whiff).mean(), 1),
                                mix={r['pitch_type']: r['usage'] for r in types if r['n'] >= 10},
                                velo={r['pitch_type']: r['velo'] for r in types if r['n'] >= 10},
                                ivb={r['pitch_type']: r['ivb'] for r in types if r['n'] >= 10},
                                hb={r['pitch_type']: r['hb'] for r in types if r['n'] >= 10},
                                whiff_by={r['pitch_type']: r['whiff'] for r in types if r['n'] >= 10},
                                types_5pct=sum(r['usage'] >= 5 for r in types))
        out.append(dict(key=p['key'], name=p['name'], study=p['study'], from_team=t.fromTeam, to_team=t.toTeam, before=after - 1, after=after,
                        fip_before=round(float(t.a_fip), 2), fip_after=round(float(t.b_fip), 2), forecast=round(float(t.pred_ridge), 2) if pd.notna(t.pred_ridge) else None,
                        g_before=int(t.a_G), gs_before=int(t.a_GS), g_after=int(t.b_G), gs_after=int(t.b_GS), seasons=rows))
    return out


def run_checks(raw, d, refs):
    integrity = []
    auto = raw.description.astype(str).str.startswith('automatic_')
    for p in PITCHERS:
        for y in LAB_SEASONS:
            s = raw[(raw.pitcher == p['id']) & (raw.season == y)]
            if len(s) < 100:
                continue
            k = s[['game_pk', 'at_bat_number', 'pitch_number']].duplicated().sum()
            dd = d[(d.pitcher == p['id']) & (d.season == y)]
            miss = int(dd[['velo', 'spin', 'pfx_x', 'pfx_z', 'plate_x', 'plate_z']].isna().any(axis=1).sum())
            rng = int(((dd.velo < 60) | (dd.velo > 106) | (dd.spin > 3800) | (dd.pfx_x.abs() > 3) | (dd.pfx_z.abs() > 3)).sum())
            pa_last = s.groupby(['game_pk', 'at_bat_number']).events.last().notna().sum()
            pa_any = s.events.notna().sum()
            rel_miss = int(dd[['rel_side', 'rel_z', 'ext']].isna().any(axis=1).sum())
            rel_rng = int(((dd.rel_z < 3) | (dd.rel_z > 8) | (dd.ext < 4) | (dd.ext > 8.5) | (dd.rel_side.abs() > 4.5)).sum())
            integrity.append(dict(pitcher=p['name'], season=y, pitches=int(len(s)), duplicates=int(k), missing=miss, out_of_range=rng,
                                  release_missing=rel_miss, release_out_of_range=rel_rng, automatic=int(auto[s.index].sum()),
                                  unclassified=int(((s.pitch_type.isna() | s.pitch_type.isin(NOT_PITCHES)) & ~auto[s.index]).sum()),
                                  one_event_per_pa=bool(pa_last == pa_any), passed=bool(k == 0 and rng == 0 and rel_rng == 0 and pa_last == pa_any)))
    ref = []
    src = refs['sources']
    for c in refs['pitch_checks']:
        s = d[(d.pitcher == c['pitcher']) & (d.season == c['season']) & (d.pitch_type == c['pitch'])]
        obs = dict(avg_mph=round(s.velo.mean(), 1), top_mph=round(s.velo.max(), 1), spin=round(s.spin.mean()), zone_pct=round(100 * s.zone.between(1, 9).mean()))
        tol = dict(avg_mph=0.05, top_mph=0.05, spin=0.5, zone_pct=0.5)
        for m in ('avg_mph', 'top_mph', 'spin', 'zone_pct'):
            ref.append(dict(source=c['source'], title=src[c['source']]['title'], url=src[c['source']]['url'], season=c['season'],
                            pitcher=c['pitcher'], item=f"{NAMES[c['pitch']]} {m.replace('_', ' ')}", published=c[m], computed=obs[m],
                            passed=bool(abs(obs[m] - c[m]) <= tol[m] + 1e-9)))
    AB = {'1B', '2B', '3B', 'HR', 'OUT', 'K'}
    for c in refs['season_checks']:
        s = d[(d.pitcher == c['pitcher']) & (d.season == c['season'])]
        pa = s[s.event.notna()]
        m = c['metric']
        if m == 'strikeouts': v = int((pa.event == 'K').sum())
        elif m == 'walks': v = int((pa.event == 'BB').sum())
        elif m == 'k_pct': v = round(100 * (pa.event == 'K').mean(), 1)
        elif m == 'bb_pct': v = round(100 * (pa.event == 'BB').mean(), 1)
        elif m == 'pitches_per_pa': v = round(len(s) / len(pa), 2)
        elif m == 'whiff_pct': v = round(100 * s.whiff.sum() / s.swing.sum(), 1)
        elif m == 'hard_hit_pct':
            bip = s[(s.code == 'X') & s.launch_speed.notna()]; v = round(100 * (bip.launch_speed >= 95).mean(), 1)
        elif m.startswith(('hits_', 'ab_', 'k_')) and m != 'k_pct':
            kind, t = m.split('_'); e = s[(s.pitch_type == t) & s.event.notna()].event
            v = int(e.isin({'1B', '2B', '3B', 'HR'}).sum()) if kind == 'hits' else int(e.isin(AB).sum()) if kind == 'ab' else int((e == 'K').sum())
        elif m.startswith('velo_'): v = round(s[s.pitch_type == m[5:]].velo.mean(), 1)
        else: raise ValueError(m)
        ref.append(dict(source=c['source'], title=src[c['source']]['title'], url=src[c['source']]['url'], season=c['season'], pitcher=c['pitcher'],
                        item=m.replace('_', ' '), published=c['value'], computed=v, quote=c.get('quote'), paraphrase=c.get('paraphrase'),
                        passed=bool(abs(v - c['value']) <= (0.05 if isinstance(c['value'], float) else 0) + 1e-9)))
    for c in refs.get('movement_checks', []):
        s = d[(d.pitcher == c['pitcher']) & (d.season == c['season']) & (d.pitch_type == c['pitch'])]
        v = round(float(s.hb.mean()), 2)
        ref.append(dict(source=c['source'], title=src[c['source']]['title'], url=src[c['source']]['url'], season=c['season'], pitcher=c['pitcher'],
                        item=f"{NAMES[c['pitch']]} horizontal break (in, + arm side)", published=c['hb'], computed=v, paraphrase=c['paraphrase'],
                        tolerance=1.0, passed=bool(abs(v - c['hb']) <= 1.0 + 1e-9)))
    for c in refs.get('window_checks', []):
        s = d[(d.pitcher == c['pitcher']) & (d.season == c['season'])]
        if c['first_games']:
            s = s[s.game_date.isin(sorted(s.game_date.unique())[:c['first_games']])]
        x = s[s.pitch_type == c['pitch']]
        v = round(float(x.hb.abs().mean() if c['metric'] == 'hb_abs' else x[c['metric']].mean()), 2)
        label = {'velo': 'velocity', 'ivb': 'induced vertical break', 'hb_abs': 'horizontal break'}[c['metric']]
        span = f"first {c['first_games']} games" if c['first_games'] else 'full season'
        ref.append(dict(source=c['source'], title=src[c['source']]['title'], url=src[c['source']]['url'], season=c['season'], pitcher=c['pitcher'],
                        item=f"{NAMES[c['pitch']]} {label}, {span}", published=c['value'], computed=v, quote=c['quote'],
                        tolerance=0.1, passed=bool(abs(v - c['value']) <= 0.1 + 1e-9)))
    return dict(integrity=integrity, reference=ref, n_reference=len(ref), n_passed=sum(r['passed'] for r in ref))


def build_page(payload):
    markup = (ROOT / 'src' / 'arsenal.html').read_text()
    out = markup.replace('/*__STYLE__*/', (ROOT / 'src' / 'arsenal.css').read_text()).replace('/*__JS__*/', (ROOT / 'src' / 'arsenal.js').read_text())
    blob = json.dumps(payload, separators=(',', ':'), ensure_ascii=False, allow_nan=False, default=lambda o: o.item() if hasattr(o, 'item') else str(o))
    out = out.replace('__PAYLOAD__', blob.replace('<', '\\u003c'))
    (ROOT / 'public').mkdir(exist_ok=True)
    (ROOT / 'public' / 'arsenal-lab.html').write_text(out, encoding='utf-8')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--snapshot', help='folder holding statcast_2024/2025/2026.csv.gz; runs the league stage')
    ap.add_argument('--download', action='store_true', help='fetch the pinned Statcast copy into --snapshot first')
    ap.add_argument('--data-only', action='store_true')
    a = ap.parse_args()
    if a.download:
        download(Path(a.snapshot))
    if a.snapshot:
        league_stage(Path(a.snapshot))
    payload = page_stage()
    if not a.data_only:
        build_page(payload)
    c = payload['checks']
    print(f"reference checks {c['n_passed']}/{c['n_reference']}, integrity {sum(r['passed'] for r in c['integrity'])}/{len(c['integrity'])}")


if __name__ == '__main__':
    main()
