"""League-wide Statcast data-quality checks.

Each check takes the pitch-level table in Baseball Savant's column format and returns a dict with the
issue-log fields plus the tables behind it. Checks add dq_ columns to the table. They never delete a
pitch. A bad value is blanked and the original is kept in a *_raw column beside it.

The logic follows the single-pitcher audit in code/statcast-audit, rewritten so it runs on every
pitcher at once without row-by-row loops. tests/test_audit_lib.py covers each check, and
tests/test_reproduces_scott.py confirms it gives the same answers as the hand-built audit.
"""
import glob
import numpy as np
import pandas as pd

import config as C


# ------------------------------------------------------------------ helpers
def result(check, found, affects, action, rows=0, status='Passed', **tables):
    return dict(check=check, found=found, affects=affects, action=action, rows=int(rows), status=status, tables=tables)


def ip_text(outs):
    """330 outs -> '110.0'. Baseball writes thirds of an inning as .1 and .2."""
    outs = int(outs)
    return f'{outs // 3}.{outs % 3}'


def outs_from_ip(ip):
    """'47.1' or 47.1 -> 142 outs."""
    whole, _, frac = f'{float(ip):.1f}'.partition('.')
    return int(whole) * 3 + int(frac)


# ------------------------------------------------------------------ load and prepare
def load(paths):
    """Read one or more Savant exports (csv, csv.gz or parquet) into one table."""
    files = sorted(set(sum([glob.glob(str(p)) for p in ([paths] if isinstance(paths, str) else paths)], [])))
    if not files:
        raise FileNotFoundError(f'No input files match {paths}')
    parts = [pd.read_parquet(f) if f.endswith('.parquet') else pd.read_csv(f, low_memory=False) for f in files]
    return pd.concat(parts, ignore_index=True)


def prepare(raw):
    d = raw.copy()
    d['game_date'] = pd.to_datetime(d.game_date)
    if C.REGULAR_SEASON_ONLY and 'game_type' in d:
        d = d[d.game_type == 'R'].copy()
    d = d.reset_index(drop=True)
    if 'api_break_x_arm' in d:
        d['hb'] = d.api_break_x_arm * 12                      # arm-side horizontal break, inches
    else:                                                     # older exports: build it from pfx_x and the pitcher's hand
        d['hb'] = np.where(d.p_throws == 'R', -d.pfx_x, d.pfx_x) * 12
    d['ivb'] = d.pfx_z * 12                                   # induced vertical break, inches
    d['is_pitch'] = d.release_speed.notna()
    # Savant has no park column. When the schedule's park name was added (snapshot.py), use it, so neutral-site
    # games such as the Mexico City and Field of Dreams games count for the park they were played in.
    d['venue'] = d.venue_name.fillna(d.home_team) if 'venue_name' in d else d.home_team
    for c in ['release_pos_z', 'arm_angle']:                  # not in every export. Reported as blank when missing
        if c not in d:
            d[c] = np.nan
    return d


# ------------------------------------------------------------------ validate
def check_duplicates(d):
    dup = d.duplicated(C.PITCH_KEY, keep=False)              # keep=False marks every copy, including the first
    d['dq_duplicate'] = dup
    games = d[dup].groupby(['game_pk', 'game_date', 'venue']).size().reset_index(name='rows')
    n = int(dup.sum())
    return result('Duplicate pitches', f'{n} rows share a game, plate appearance and pitch number, in {len(games)} games',
                  'Every pitch-level count', 'Flagged. Keep one copy per key before counting' if n else 'None needed',
                  n, 'Routed' if n else 'Passed', games=games)


def check_missing_tracking(d):
    miss = ~d.is_pitch
    d['dq_untracked'] = miss
    why = d[miss].description.value_counts().rename_axis('description').reset_index(name='rows')
    n = int(miss.sum())
    return result('Missing tracking', f'{n} rows have no speed, spin or movement. Most are pitch clock calls with no pitch thrown'
                  if n else 'Every row has tracking', 'Pitch averages and pitch counts',
                  'Kept for ball-strike counts, left out of pitch metrics', n, 'Resolved' if n else 'Passed', by_description=why)


def check_spin_coverage(d):
    gap = d.is_pitch & d.release_spin_rate.isna()
    d['dq_spin_missing'] = gap
    t = d[d.is_pitch]
    po = t.groupby(['pitcher', 'game_pk', 'game_date', 'venue']).agg(tracked=('is_pitch', 'size'),
                                                                     no_spin=('dq_spin_missing', 'sum')).reset_index()
    po['share'] = po.no_spin / po.tracked
    po['outage'] = (po.share >= C.SPIN_OUTAGE_SHARE) & (po.tracked >= C.SPIN_OUTAGE_MIN_PITCHES)
    gm = t.groupby(['game_pk', 'game_date', 'venue']).agg(tracked=('is_pitch', 'size'), no_spin=('dq_spin_missing', 'sum')).reset_index()
    gm['share'] = gm.no_spin / gm.tracked
    gm['outage'] = (gm.share >= C.SPIN_OUTAGE_SHARE) & (gm.tracked >= C.SPIN_OUTAGE_MIN_PITCHES)
    vn = gm.groupby('venue').agg(games=('game_pk', 'size'), outage_games=('outage', 'sum'), tracked=('tracked', 'sum'),
                                 no_spin=('no_spin', 'sum')).reset_index()
    vn['no_spin_pct'] = (vn.no_spin / vn.tracked * 100).round(2)
    d['dq_spin_outage_outing'] = d.set_index(['pitcher', 'game_pk']).index.isin(po[po.outage].set_index(['pitcher', 'game_pk']).index)
    n = int(gap.sum())
    return result('Spin coverage', f'{n} tracked pitches have no spin. {int(po.outage.sum())} outings and {int(gm.outage.sum())} games lost spin on every pitch',
                  'Spin-based pitch metrics for those outings', 'Flagged. Spin averages use the remaining pitches. Outage games routed for a backfill check',
                  n, 'Routed' if n else 'Passed', outings=po, games=gm, venues=vn.sort_values('no_spin_pct', ascending=False))


def check_schema(d):
    empty = [c for c in d.columns if d[c].isna().all()]
    return result('Schema drift', f'{len(empty)} columns are empty in every row' + (f': {", ".join(empty)}' if empty else ''),
                  'Anyone joining on these fields', 'Dropped from the clean file and documented' if empty else 'None needed',
                  0, 'Resolved' if empty else 'Passed', empty=pd.DataFrame({'column': empty}))


def check_implausible_spin(d):
    low = d.is_pitch & (d.release_spin_rate < C.SPIN_FLOOR) & ~d.pitch_type.isin(C.SPIN_FLOOR_EXEMPT)
    d['release_spin_rate_raw'] = d.release_spin_rate
    d['dq_spin_implausible'] = low
    rows = d[low][['game_date', 'game_pk', 'venue', 'pitcher', 'player_name', 'pitch_type', 'release_speed', 'release_spin_rate']].copy()
    d.loc[low, 'release_spin_rate'] = np.nan                  # blank the bad reading, keep the original in release_spin_rate_raw
    n = int(low.sum())
    return result('Implausible spin', f'{n} pitches read under {C.SPIN_FLOOR} rpm on pitches other than knuckleballs',
                  'Spin averages and any model that uses spin', 'Set to blank, original kept in release_spin_rate_raw',
                  n, 'Resolved' if n else 'Passed', pitches=rows)


def check_ranges(d):
    t = d[d.is_pitch]
    cols = [c for c in C.RANGES if c in t]
    oor = {c: int(((t[c] < C.RANGES[c][0]) | (t[c] > C.RANGES[c][1])).sum()) for c in cols}
    mask = np.zeros(len(d), bool)
    for c in cols:
        lo, hi = C.RANGES[c]
        mask |= (d.is_pitch & ((d[c] < lo) | (d[c] > hi))).to_numpy()
    d['dq_out_of_range'] = mask
    n = sum(oor.values())
    missing = [c for c in C.RANGES if c not in t]
    found = ('No value falls outside its expected range' if n == 0 else '; '.join(f'{c} {v}' for c, v in oor.items() if v))
    if missing:
        found += f'. Not in this export: {", ".join(missing)}'
    return result('Value ranges', found, 'Models that read raw tracking values', 'Flagged for review' if n else 'None needed',
                  n, 'Routed' if n else 'Passed', counts=pd.DataFrame({'column': list(oor), 'out_of_range': list(oor.values())}))


def check_field_agreement(d):
    if not {'api_break_x_arm', 'pfx_x', 'p_throws'} <= set(d.columns):
        return result('Field agreement', 'api_break_x_arm is not in this export, so the check was skipped', 'Movement charts', 'None', 0, 'Passed')
    t = d[d.is_pitch & d.api_break_x_arm.notna() & d.pfx_x.notna()]
    expected = np.where(t.p_throws == 'R', -t.pfx_x, t.pfx_x)
    gap = (t.api_break_x_arm - expected).abs()
    bad = gap > C.FIELD_GAP_FT
    d['dq_field_gap'] = False
    d.loc[t.index[bad.to_numpy()], 'dq_field_gap'] = True
    by_hand = t.assign(agree=~bad).groupby('p_throws').agg(pitches=('agree', 'size'), agree=('agree', 'mean')).reset_index()
    by_hand['agree'] = (by_hand.agree * 100).round(2)
    n = int(bad.sum())
    return result('Field agreement', f'Arm-side break and pfx_x agree on {100 - n / max(len(t), 1) * 100:.2f}% of pitches once the sign is flipped for the pitcher\'s hand (largest gap {gap.max():.3f} ft)',
                  'Movement charts that mix the two fields', 'Documented the sign rule' if n == 0 else 'Flagged. Check the sign rule by hand',
                  n, 'Passed' if n == 0 else 'Routed', by_hand=by_hand)


def check_sequence(d):
    s = d.sort_values(C.PITCH_KEY)
    expected = s.groupby(['game_pk', 'at_bat_number']).cumcount() + 1
    broken = s.pitch_number != expected
    pa_bad = s[broken].groupby(['game_pk', 'at_bat_number']).size()
    bad_cnt = int(((d.balls > 3) | (d.strikes > 2)).sum())
    n_pa = d.groupby(['game_pk', 'at_bat_number']).ngroups
    d['dq_sequence'] = d.set_index(['game_pk', 'at_bat_number']).index.isin(pa_bad.index)
    n = len(pa_bad) + bad_cnt
    return result('Pitch sequence', f'{len(pa_bad)} of {n_pa} plate appearances skip a pitch number and {bad_cnt} rows show more than 3 balls or 2 strikes',
                  'Count-based splits', 'Flagged for review' if n else 'None needed', n, 'Routed' if n else 'Passed',
                  broken_pas=pa_bad.reset_index(name='rows'))


def check_pitch_tags(d):
    """Nearest-centroid check inside each pitcher-season.

    For each pitcher and season, the center of each pitch type is the median speed, horizontal break and
    vertical break. Each pitch is measured against every center after dividing by that pitcher-season's
    standard deviations. A pitch is flagged when another type's center is at least 40 percent closer than
    its own tag's center.
    """
    f = C.TAG_FEATURES
    p = d[d.is_pitch & d.pitch_type.notna() & ~d.pitch_type.isin(C.TAG_EXCLUDE)].dropna(subset=f)
    size = p.groupby(['pitcher', 'game_year']).size()
    ok = size[size >= C.TAG_MIN_PITCHER_SEASON].index
    p = p[p.set_index(['pitcher', 'game_year']).index.isin(ok)]
    ps = ['pitcher', 'game_year']
    cent = p.groupby(ps + ['pitch_type'])[f].median()
    cnt = p.groupby(ps + ['pitch_type']).size().rename('n')
    sd = p.groupby(ps)[f].std().add_prefix('sd_')
    cand = cent[cnt >= C.TAG_MIN_CANDIDATE].reset_index().rename(columns={'pitch_type': 'cand', **{c: 'c_' + c for c in f}})
    x = p[ps + ['pitch_type'] + f].reset_index().merge(sd.reset_index(), on=ps)
    m = x.merge(cand, on=ps)
    m['dist'] = np.sqrt(sum(((m['c_' + c] - m[c]) / m['sd_' + c]) ** 2 for c in f))
    m = m.sort_values(['index', 'cand'])                     # alphabetical order breaks ties the same way the hand audit did
    near = m.loc[m.groupby('index').dist.idxmin(), ['index', 'cand', 'dist']].set_index('index')
    own = x.merge(cent.reset_index().rename(columns={c: 'o_' + c for c in f}), on=ps + ['pitch_type']).set_index('index')
    own_dist = np.sqrt(sum(((own['o_' + c] - own[c]) / own['sd_' + c]) ** 2 for c in f))
    j = near.join(own_dist.rename('own'))
    j['tag'] = d.loc[j.index, 'pitch_type']
    flag = (j.cand != j.tag) & (j.dist < j.own * C.TAG_RATIO)
    d['dq_tag_review'] = False
    d['dq_tag_looks_like'] = None
    d.loc[j.index[flag], 'dq_tag_review'] = True
    d.loc[j.index[flag], 'dq_tag_looks_like'] = j.cand[flag]
    flags = d[d.dq_tag_review][['game_date', 'game_pk', 'pitcher', 'player_name', 'game_year', 'pitch_type', 'dq_tag_looks_like',
                                'release_speed', 'hb', 'ivb', 'inning']].copy()
    all_cnt = d[d.is_pitch & d.pitch_type.notna()].groupby(ps + ['pitch_type']).size().rename('n').reset_index()
    rare = all_cnt[all_cnt.n <= C.RARE_TAG_MAX]
    by_ps = flags.groupby(ps).size().rename('tag_flags')
    n = int(flag.sum())
    return result('Pitch tags vs movement', f'{n} pitches sit much closer to another of the same pitcher\'s pitch types than to their own tag, '
                  f'across {by_ps.size} pitcher-seasons. {len(rare)} pitch types were thrown {C.RARE_TAG_MAX} or fewer times in a season',
                  'Usage, whiff and run-value splits by pitch type', 'Routed for video review. Tags left as published until confirmed',
                  n, 'Routed' if n else 'Passed', flags=flags, rare=rare, by_pitcher_season=by_ps.reset_index(),
                  checked=pd.DataFrame({'pitcher_seasons_checked': [len(ok)], 'pitcher_seasons_skipped': [int((size < C.TAG_MIN_PITCHER_SEASON).sum())]}))


def check_outing_shifts(d, spin):
    """Compare each outing's primary fastball with the pitcher's season average, then explain each flag.

    Explanations are tried in order. The park-wide rule is new in the league version: when most pitchers
    in the same game moved the same way, the tracking moved, not the pitchers.
    """
    p = d[d.is_pitch & d.pitch_type.notna()].copy()
    fb_use = p[p.pitch_type.isin(C.FASTBALLS)].groupby(['pitcher', 'game_year', 'pitch_type']).size().rename('n').reset_index()
    prim = fb_use.sort_values('n', ascending=False).drop_duplicates(['pitcher', 'game_year']).set_index(['pitcher', 'game_year']).pitch_type
    p['primary'] = p.set_index(['pitcher', 'game_year']).index.map(prim)
    fb = p[p.pitch_type == p.primary]
    season = fb.groupby(['pitcher', 'game_year'])[['hb', 'ivb', 'release_speed', 'release_pos_z', 'arm_angle']].mean()
    keys = ['pitcher', 'player_name', 'game_year', 'game_pk', 'game_date', 'venue']
    gm = fb.groupby(keys).agg(fastball=('pitch_type', 'first'), n=('hb', 'size'), hb=('hb', 'mean'), ivb=('ivb', 'mean'),
                              velo=('release_speed', 'mean'), relz=('release_pos_z', 'mean'), arm=('arm_angle', 'mean')).reset_index()
    idx = pd.MultiIndex.from_frame(gm[['pitcher', 'game_year']])
    for c, src in [('hb', 'hb'), ('ivb', 'ivb'), ('velo', 'release_speed'), ('relz', 'release_pos_z'), ('arm', 'arm_angle')]:
        gm['d_' + c] = gm[c].to_numpy() - season[src].reindex(idx).to_numpy()
    # other pitch types in the same outing: mean horizontal-break deviation from each type's season average
    for ax in ['hb', 'ivb']:
        p[ax + '_dev'] = p[ax] - p.groupby(['pitcher', 'game_year', 'pitch_type'])[ax].transform('mean')
    ot = p[p.pitch_type != p.primary].groupby(['pitcher', 'game_pk', 'pitch_type']).agg(
        n=('hb', 'size'), hb_dev=('hb_dev', 'mean'), ivb_dev=('ivb_dev', 'mean')).reset_index()
    ot = ot[ot.n >= C.OTHER_TYPES_MIN_PITCHES]
    gkey = pd.MultiIndex.from_frame(gm[['pitcher', 'game_pk']])
    gm['other_types_hb'] = gkey.map(ot.groupby(['pitcher', 'game_pk']).hb_dev.mean())
    gm['other_types_n'] = gkey.map(ot.groupby(['pitcher', 'game_pk']).size()).fillna(0).astype(int)
    # which axis moved most for the fastball, and what share of his other pitch types moved the same way on it
    gm['axis'] = np.where(gm.d_hb.abs() >= gm.d_ivb.abs(), 'hb', 'ivb')
    ot = ot.merge(gm[['pitcher', 'game_pk', 'axis', 'd_hb', 'd_ivb']], on=['pitcher', 'game_pk'])
    fb_move = np.where(ot.axis == 'hb', ot.d_hb, ot.d_ivb)
    oth_move = np.where(ot.axis == 'hb', ot.hb_dev, ot.ivb_dev)
    ot['with_fastball'] = (np.sign(oth_move) == np.sign(fb_move)) & (np.abs(oth_move) >= C.OTHER_TYPES_IN)
    gm['other_types_moved_share'] = gkey.map(ot.groupby(['pitcher', 'game_pk']).with_fastball.mean())
    gm['flag'] = ((gm.d_hb.abs() >= C.SHIFT_MOVE_IN) | (gm.d_ivb.abs() >= C.SHIFT_MOVE_IN) | (gm.d_velo.abs() >= C.SHIFT_VELO_MPH)) & (gm.n >= C.SHIFT_MIN_PITCHES)
    # park-wide shift: most pitchers in the game moved the same direction
    q = gm[gm.n >= C.SHIFT_MIN_PITCHES]
    def park_wide(g):
        if len(g) < C.PARK_SHIFT_MIN_PITCHERS:
            return False
        up, dn = (g.d_hb >= C.PARK_SHIFT_IN).mean(), (g.d_hb <= -C.PARK_SHIFT_IN).mean()
        up_v, dn_v = (g.d_ivb >= C.PARK_SHIFT_IN).mean(), (g.d_ivb <= -C.PARK_SHIFT_IN).mean()
        return max(up, dn, up_v, dn_v) >= C.PARK_SHIFT_SHARE
    pw = q.groupby('game_pk')[['d_hb', 'd_ivb']].apply(park_wide)
    gm['park_wide_shift'] = gm.game_pk.map(pw).fillna(False).astype(bool)
    out = spin['tables']['outings']
    outage = set(map(tuple, out[out.outage][['pitcher', 'game_pk']].to_numpy()))
    def explain(r):
        if not r.flag:
            return ''
        if r.venue in C.ALTITUDE_PARKS or r.venue in C.ALTITUDE_PARKS.values():
            return f'Legitimate. {C.ALTITUDE_PARKS.get(r.venue, r.venue)} changes movement for every pitcher'
        if (r.pitcher, r.game_pk) in outage:
            return 'Likely capture issue. The park recorded no spin for any of his pitches that day'
        if r.park_wide_shift:
            return 'Likely park calibration. Most pitchers in the same game moved the same way'
        if r.other_types_n and r.other_types_moved_share >= C.OTHER_TYPES_SHARE:
            return 'Likely tracking calibration. His other pitches shifted the same way'
        if r.other_types_n and r.other_types_moved_share > 0:
            return 'Needs video. Some of his pitches moved and others held, which points to the pitcher'
        return 'Needs video. Only his fastball moved'
    gm['note'] = gm.apply(explain, axis=1)
    fg = gm[gm.flag]
    breakdown = fg.note.str.split('.').str[0].value_counts().rename_axis('verdict').reset_index(name='outings')
    pw_games = gm[gm.park_wide_shift].groupby(['game_pk', 'game_date', 'venue']).size().reset_index(name='pitchers')
    return result('Outing-level shifts', f'{len(fg)} of {len(gm)} outings moved at least {C.SHIFT_MOVE_IN:g} inches or {C.SHIFT_VELO_MPH:g} mph from the '
                  f'pitcher\'s season fastball average. {len(pw_games)} games show a park-wide shift',
                  'Game-level reports and in-season trend lines', 'Each flag carries a verdict. Only "Needs video" outings go to a person',
                  len(fg), 'Reviewed' if len(fg) else 'Passed', outings=gm, verdicts=breakdown, park_wide_games=pw_games)


# ------------------------------------------------------------------ reconcile
def innings_from_game_state(d):
    """Outs each pitcher recorded, counted from the game state.

    Counting outs from each plate appearance's final event misses outs made on the bases during a plate
    appearance, such as caught stealing and pickoffs. Here the outs for a plate appearance are the change in
    outs before the next one.

    In a file that holds whole games (both halves of each inning, every pitcher), the next plate appearance is
    the next one in the game, whoever pitched it. When it falls in a new half-inning, the half ended at 3 outs.
    The game's last plate appearance ended at 3 outs in a top half, and in a bottom half unless the home team
    won on it. In a file that holds one pitcher's outings, the next plate appearance is his own next one, and
    for his last one of a game the outs are those made during it plus the outs on its result.
    """
    s = d.sort_values(['game_pk', 'at_bat_number', 'pitch_number'])
    agg = dict(inning=('inning', 'first'), o0=('outs_when_up', 'first'), oL=('outs_when_up', 'last'), ev=('events', 'last'),
               p0=('pitch_number', 'first'))
    side = 'inning_topbot' if 'inning_topbot' in s else None
    if side:
        agg['half'] = (side, 'first')
    for c in ['home_score', 'away_score']:
        if c in s:
            agg[c] = (c, 'last')
    pa = s.groupby(['game_year', 'game_pk', 'pitcher', 'at_bat_number']).agg(**agg).reset_index()
    pa = pa.sort_values(['game_pk', 'at_bat_number', 'p0']).reset_index(drop=True)
    ev_outs = pa.ev.map(C.OUTS_ON_EVENT).fillna(0)
    # the pitcher's own next plate appearance (single-pitcher files)
    g = pa.groupby(['game_pk', 'pitcher'])
    nxt_inning, nxt_o0 = g.inning.shift(-1), g.o0.shift(-1)
    own = np.where(nxt_inning.isna(), (pa.oL - pa.o0) + ev_outs, np.where(nxt_inning == pa.inning, nxt_o0 - pa.o0, 3 - pa.o0))
    pa['outs'] = own
    if side:
        whole = pa.groupby('game_pk').half.transform('nunique') == 2           # both halves present: a whole-game file
        gg = pa.groupby('game_pk')
        n_inn, n_half, n_o0 = gg.inning.shift(-1), gg.half.shift(-1), gg.o0.shift(-1)
        same_half = (n_inn == pa.inning) & (n_half == pa.half)
        if {'home_score', 'away_score'} <= set(pa.columns):
            behind = pa.home_score < pa.away_score                             # before the last play
            bottom_last = np.where(pa.ev == 'truncated_pa', np.where(behind, 3 - pa.o0, 0), (pa.oL - pa.o0) + ev_outs)
        else:
            bottom_last = (pa.oL - pa.o0) + ev_outs
        game_level = np.select([same_half, n_inn.notna(), pa.half == 'Top'], [n_o0 - pa.o0, 3 - pa.o0, 3 - pa.o0], bottom_last)
        pa['outs'] = np.where(whole, game_level, own)
    pa['outs_naive'] = ev_outs
    # starters: the pitcher who threw his team's first pitch of the game, in the first inning
    side = 'inning_topbot' if 'inning_topbot' in s else None
    o = s.sort_values(['game_pk', 'at_bat_number', 'pitch_number'])
    if side:
        first = o.groupby(['game_pk', side]).first()
        starters = first[first.inning == 1].reset_index()[['game_pk', 'pitcher']]
    else:                                                     # single-team files without the half-inning column
        mi = o.groupby(['game_pk', 'pitcher']).inning.min()
        starters = mi[mi == 1].reset_index()[['game_pk', 'pitcher']]
    starters['gs'] = 1
    ev = s[s.events.notna()]
    tot = pa.groupby(['pitcher', 'game_year']).agg(games=('game_pk', 'nunique'), outs=('outs', 'sum'), outs_naive=('outs_naive', 'sum'),
                                                   pa=('at_bat_number', 'size')).reset_index()
    gs = starters.merge(pa[['game_pk', 'game_year']].drop_duplicates(), on='game_pk').groupby(['pitcher', 'game_year']).gs.sum()
    k = ev[ev.events.isin(C.STRIKEOUTS)].groupby(['pitcher', 'game_year']).size().rename('k')
    bb = ev[ev.events.isin(C.WALKS)].groupby(['pitcher', 'game_year']).size().rename('bb')
    tot = tot.join(gs, on=['pitcher', 'game_year']).join(k, on=['pitcher', 'game_year']).join(bb, on=['pitcher', 'game_year']).fillna({'k': 0, 'bb': 0, 'gs': 0})
    tot[['outs', 'outs_naive', 'gs', 'k', 'bb']] = tot[['outs', 'outs_naive', 'gs', 'k', 'bb']].astype(int)
    tot['ip'] = tot.outs.map(ip_text)
    tot['ip_naive'] = tot.outs_naive.map(ip_text)
    tot['outs_missed_by_events'] = tot.outs - tot.outs_naive
    gap = tot[tot.outs_missed_by_events != 0]
    return result('Innings count logic', f'Counting outs from plate appearance results alone misses {int(tot.outs_missed_by_events.sum())} outs across '
                  f'{len(gap)} pitcher-seasons. The game-state count includes outs made on the bases',
                  'Innings, ERA and per-inning rates', 'Innings come from the game-state count', int(len(gap)), 'Resolved',
                  totals=tot, plate_appearances=pa)


def reconcile_official(totals, official):
    """Compare game-state totals with an official line.

    official: one row per pitcher-season with columns pitcher (MLBAM id), game_year, IP, GS, SO, BB.
    """
    o = official.copy()
    o['outs_official'] = o.IP.map(outs_from_ip)
    m = totals.merge(o, on=['pitcher', 'game_year'], how='left')
    m['matched'] = (m.outs == m.outs_official) & (m.gs == m.GS) & (m.k == m.SO) & (m.bb == m.BB)
    has = m.outs_official.notna()
    bad = m[has & ~m.matched]
    return result('Totals vs official lines', f'{int(m.matched.sum())} of {int(has.sum())} pitcher-seasons match the official innings, starts, '
                  f'strikeouts and walks exactly', 'Season totals in any report built from this data',
                  'Mismatches routed for review' if len(bad) else 'None needed', len(bad), 'Routed' if len(bad) else 'Passed',
                  comparison=m, mismatches=bad)


def check_ids(d, register):
    """Match every player ID with the Chadwick register and flag namesakes.

    register: the Chadwick people table with key_mlbam, name_first, name_last, birth_year.
    """
    reg = register[register.key_mlbam.notna()].copy()
    reg['key_mlbam'] = reg.key_mlbam.astype(float).astype(int)
    known = set(reg.key_mlbam)
    roles = {'pitcher': d.pitcher.dropna().astype(int).unique(), 'batter': d.batter.dropna().astype(int).unique()}
    fcols = [c for c in d.columns if c.startswith('fielder_')]
    roles['fielder'] = pd.unique(d[fcols].stack().dropna().astype(int)) if fcols else np.array([], int)
    match = pd.DataFrame([dict(role=r, ids=len(v), matched=int(np.isin(v, list(known)).sum())) for r, v in roles.items()])
    reg['name'] = (reg.name_first.fillna('') + ' ' + reg.name_last.fillna('')).str.strip()
    same = reg.groupby('name').key_mlbam.transform('size')
    namesake = reg[(same > 1)]
    ps = pd.DataFrame({'pitcher': roles['pitcher']}).merge(reg[['key_mlbam', 'name']], left_on='pitcher', right_on='key_mlbam', how='left')
    ps['register_entries_with_name'] = ps.name.map(reg.name.value_counts()).fillna(0).astype(int)
    risk = ps[ps.register_entries_with_name > 1].drop(columns='key_mlbam')
    unmatched = int((match.ids - match.matched).sum())
    return result('Player IDs', '; '.join(f'{r.matched} of {r.ids} {r.role}s' for r in match.itertuples()) + ' match the Chadwick register. '
                  f'{len(risk)} pitchers share their name with another register entry', 'Any join to other databases',
                  'Join on the MLBAM ID only. Never on names', unmatched + len(risk), 'Resolved' if len(risk) or unmatched else 'Passed',
                  matches=match, namesake_pitchers=risk)


# ------------------------------------------------------------------ run everything
def run(raw, register=None, official=None):
    d = prepare(raw)
    res = {}
    res['dup'] = check_duplicates(d)
    res['untracked'] = check_missing_tracking(d)
    res['spin'] = check_spin_coverage(d)
    res['schema'] = check_schema(d)
    res['bad_spin'] = check_implausible_spin(d)
    res['ranges'] = check_ranges(d)
    res['fields'] = check_field_agreement(d)
    res['sequence'] = check_sequence(d)
    res['tags'] = check_pitch_tags(d)
    res['shifts'] = check_outing_shifts(d, res['spin'])
    res['innings'] = innings_from_game_state(d)
    if official is not None:
        res['official'] = reconcile_official(res['innings']['tables']['totals'], official)
    if register is not None:
        res['ids'] = check_ids(d, register)
    return d, res


def issue_log(res):
    rows = [dict(id=f'LQ-{i:02d}', **{k: v for k, v in r.items() if k != 'tables'}) for i, r in enumerate(res.values(), 1)]
    return pd.DataFrame(rows)


def pitcher_report(d, res):
    """One row per pitcher-season with every check's count, sorted by how much needs a person's attention."""
    ps = ['pitcher', 'game_year']
    base = d.groupby(ps).agg(player_name=('player_name', 'first'), rows=('is_pitch', 'size'), tracked=('is_pitch', 'sum'),
                             untracked=('dq_untracked', 'sum'), no_spin=('dq_spin_missing', 'sum'),
                             implausible_spin=('dq_spin_implausible', 'sum'), out_of_range=('dq_out_of_range', 'sum'),
                             tag_flags=('dq_tag_review', 'sum')).reset_index()
    base['no_spin_pct'] = (base.no_spin / base.tracked.clip(lower=1) * 100).round(2)
    base['tag_flag_pct'] = (base.tag_flags / base.tracked.clip(lower=1) * 100).round(2)
    o = res['shifts']['tables']['outings']
    sh = o.groupby(ps).agg(outings=('game_pk', 'size'), shift_outings=('flag', 'sum'),
                           needs_video=('note', lambda s: int(s.str.startswith('Needs video').sum()))).reset_index()
    base = base.merge(sh, on=ps, how='left')
    tot = res['innings']['tables']['totals'][ps + ['gs', 'ip', 'ip_naive', 'outs_missed_by_events', 'k', 'bb']]
    base = base.merge(tot, on=ps, how='left')
    if 'ids' in res:
        ns = res['ids']['tables']['namesake_pitchers'][['pitcher']].assign(namesake_risk=True)
        base = base.merge(ns, on='pitcher', how='left')
        base['namesake_risk'] = base.namesake_risk.fillna(False).astype(bool)
    base['attention'] = base.tag_flags + base.implausible_spin + base.needs_video.fillna(0) * 5
    return base.sort_values(['attention', 'tracked'], ascending=[False, False]).reset_index(drop=True)


def park_report(res):
    v = res['spin']['tables']['venues'].copy()
    pw = res['shifts']['tables']['park_wide_games'].groupby('venue').size().rename('park_wide_shift_games')
    o = res['shifts']['tables']['outings']
    fl = o[o.flag].groupby('venue').size().rename('shift_outings')
    v = v.join(pw, on='venue').join(fl, on='venue').fillna({'park_wide_shift_games': 0, 'shift_outings': 0})
    v[['park_wide_shift_games', 'shift_outings']] = v[['park_wide_shift_games', 'shift_outings']].astype(int)
    return v.sort_values(['outage_games', 'no_spin_pct', 'park_wide_shift_games'], ascending=False).reset_index(drop=True)
