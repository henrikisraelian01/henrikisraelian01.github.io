"""Pitcher-season features from a Statcast file, joined to Retrosheet's runs and innings.

One row per pitcher and season. Every rate is built from pitches and plate appearances in the file. Runs,
earned runs, innings, games and starts come from Retrosheet's season lines, because Statcast does not
carry earned runs and the cross-check in statcast-league shows Retrosheet's innings are the complete ones.
"""
import glob
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent

SWINGS = {'swinging_strike', 'swinging_strike_blocked', 'foul', 'foul_tip', 'hit_into_play', 'foul_bunt', 'missed_bunt', 'bunt_foul_tip', 'swinging_pitchout'}
WHIFFS = {'swinging_strike', 'swinging_strike_blocked', 'missed_bunt', 'swinging_pitchout'}
STRIKEOUTS = {'strikeout', 'strikeout_double_play'}
FASTBALLS = ['FF', 'SI']
IN_ZONE = set(range(1, 10))


def register(folder=ROOT / 'statcast-audit' / 'data' / 'chadwick'):
    files = sorted(glob.glob(str(Path(folder) / 'people-*.csv')))
    if not files:
        raise FileNotFoundError(f'No Chadwick register in {folder}. Run python ../get_data.py')
    r = pd.concat([pd.read_csv(f, dtype=str, low_memory=False, usecols=['key_mlbam', 'key_retro', 'name_first', 'name_last']) for f in files])
    r = r.dropna(subset=['key_mlbam', 'key_retro'])
    r['key_mlbam'] = r.key_mlbam.astype(float).astype(int)
    return r


def retrosheet_lines(season, folder=ROOT / 'arbitration' / 'data' / 'seasons'):
    s = pd.read_csv(Path(folder) / f'stats_{season}.csv')
    s = s[s.P_TBF.fillna(0) > 0]
    return s[['PLAYER_ID', 'P_G', 'P_GS', 'P_OUT', 'P_TBF', 'P_R', 'P_ER', 'P_SO', 'P_BB', 'P_HR', 'P_HP', 'P_SV', 'P_HLD']].rename(columns={'PLAYER_ID': 'retro_id'})


def pitch_features(d):
    """Rates per pitcher from the pitch file."""
    d = d.copy()
    d['swing'] = d.description.isin(SWINGS)
    d['whiff'] = d.description.isin(WHIFFS)
    d['in_zone'] = d.zone.isin(IN_ZONE)
    d['chase'] = d.swing & ~d.in_zone & d.zone.notna()
    d['out_zone'] = ~d.in_zone & d.zone.notna()
    d['first_pitch'] = (d.balls == 0) & (d.strikes == 0)
    d['first_strike'] = d.first_pitch & d.description.isin({'called_strike', 'swinging_strike', 'swinging_strike_blocked', 'foul', 'foul_tip',
                                                              'hit_into_play', 'foul_bunt', 'missed_bunt'})
    pa = d[d.events.notna()]
    bip = pa[pa.launch_speed.notna() & pa.estimated_woba_using_speedangle.notna()]
    g = d.groupby('pitcher')
    f = pd.DataFrame({
        'player_name': g.player_name.first(), 'throws': g.p_throws.first(), 'pitches': g.size(),
        'swing_pct': g.swing.mean(), 'whiff_pct': g.whiff.sum() / g.swing.sum().clip(lower=1),
        'zone_pct': g.in_zone.sum() / d[d.zone.notna()].groupby('pitcher').size(),
        'chase_pct': g.chase.sum() / g.out_zone.sum().clip(lower=1),
        'first_strike_pct': g.first_strike.sum() / g.first_pitch.sum().clip(lower=1),
        'run_value_per_100': g.delta_run_exp.sum() / g.size() * 100,
    })
    gp = pa.groupby('pitcher')
    f['pa'] = gp.size()
    f['k_pct'] = pa.events.isin(STRIKEOUTS).groupby(pa.pitcher).mean()
    f['bb_pct'] = (pa.events == 'walk').groupby(pa.pitcher).mean()
    f['hr_pct'] = (pa.events == 'home_run').groupby(pa.pitcher).mean()
    den = pa.groupby('pitcher').woba_denom.sum()
    f['woba'] = pa.groupby('pitcher').woba_value.sum() / den
    xw = np.where(pa.launch_speed.notna() & pa.estimated_woba_using_speedangle.notna(), pa.estimated_woba_using_speedangle, pa.woba_value)
    f['xwoba'] = pd.Series(xw, index=pa.index).groupby(pa.pitcher).sum() / den
    gb = bip.groupby('pitcher')
    f['bip'] = gb.size()
    f['xwoba_con'] = gb.estimated_woba_using_speedangle.mean()
    f['hard_hit_pct'] = (bip.launch_speed >= 95).groupby(bip.pitcher).mean()
    f['gb_pct'] = (bip.launch_angle < 10).groupby(bip.pitcher).mean()
    babip_pa = bip[~bip.events.isin(['home_run'])]
    f['babip'] = babip_pa.events.isin(['single', 'double', 'triple']).groupby(babip_pa.pitcher).mean()
    # primary fastball
    fb = d[d.pitch_type.isin(FASTBALLS)]
    use = fb.groupby(['pitcher', 'pitch_type']).size().rename('n').reset_index().sort_values('n', ascending=False).drop_duplicates('pitcher')
    prim = fb.merge(use[['pitcher', 'pitch_type']], on=['pitcher', 'pitch_type'])
    gpf = prim.groupby('pitcher')
    f['fb_type'] = use.set_index('pitcher').pitch_type
    f['fb_velo'] = gpf.release_speed.mean()
    f['fb_ivb'] = gpf.pfx_z.mean() * 12
    f['fb_share'] = gpf.size() / f.pitches
    return f.reset_index()


def season_table(statcast_file, season, reg=None):
    """Features for every pitcher in one season, with Retrosheet's lines attached."""
    d = pd.read_csv(statcast_file, low_memory=False)
    d = d[pd.to_datetime(d.game_date).dt.year == season]
    f = pitch_features(d)
    reg = register() if reg is None else reg
    f['retro_id'] = f.pitcher.map(dict(zip(reg.key_mlbam, reg.key_retro)))
    f = f.merge(retrosheet_lines(season), on='retro_id', how='left')
    f['season'] = season
    f['ip'] = f.P_OUT / 3
    f['era'] = 27 * f.P_ER / f.P_OUT
    f['ra9'] = 27 * f.P_R / f.P_OUT
    f['relief_share'] = 1 - f.P_GS / f.P_G
    return f
