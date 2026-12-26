"""Builds small synthetic Statcast tables so every check can be tested on a case where the right answer is known."""
import numpy as np
import pandas as pd

rng = np.random.default_rng(7)


def pitches(n, pitcher=1, game_pk=100, pitch_type='FF', speed=95.0, hb=8.0, ivb=16.0, spin=2300.0, home='NYM',
            year=2026, date='2026-05-01', start_ab=1, noise=0.4, throws='R', inning=1, topbot='Top'):
    """n pitches of one type, one pitch per plate appearance, with small noise around the given values."""
    sp = speed + rng.normal(0, noise, n)
    h = hb + rng.normal(0, noise, n)
    v = ivb + rng.normal(0, noise, n)
    return pd.DataFrame(dict(
        game_pk=game_pk, game_date=date, game_year=year, game_type='R', home_team=home, away_team='ATL', pitcher=pitcher,
        player_name=f'Pitcher {pitcher}', p_throws=throws, batter=np.arange(n) + 1000, pitch_type=pitch_type,
        at_bat_number=np.arange(start_ab, start_ab + n), pitch_number=1, balls=0, strikes=0, inning=inning,
        inning_topbot=topbot, outs_when_up=0, events='field_out', description='hit_into_play',
        release_speed=sp, release_spin_rate=spin, release_extension=6.5, release_pos_z=5.8, arm_angle=40.0,
        api_break_x_arm=h / 12, pfx_x=(-h if throws == 'R' else h) / 12, pfx_z=v / 12, plate_x=0.0, plate_z=2.5))


def arsenal(pitcher=1, game_pk=100, n_ff=60, n_sl=40, start_ab=1, **kw):
    ff = pitches(n_ff, pitcher, game_pk, 'FF', 95, 8, 16, start_ab=start_ab, **kw)
    sl = pitches(n_sl, pitcher, game_pk, 'SL', 85, -5, 2, start_ab=start_ab + n_ff, **kw)
    return pd.concat([ff, sl], ignore_index=True)


def season(pitcher=1, games=6, home='NYM', first_game=100, **kw):
    """A pitcher's season: several outings with the same arsenal, plate appearance numbers unique per game."""
    return pd.concat([arsenal(pitcher, first_game + g, home=home, date=f'2026-05-{g + 1:02d}', **kw) for g in range(games)], ignore_index=True)
