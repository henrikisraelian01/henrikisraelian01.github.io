"""Second pass: resolve every routed and open item from the first audit.

Each decision is written into the file with the original value kept beside it.
"""
import pandas as pd, numpy as np
from pathlib import Path
HERE = Path(__file__).resolve().parent
OUT = str(HERE / 'output') + '/'

c = pd.read_csv(OUT + 'scott_statcast_clean.csv', low_memory=False)
c['hb'] = c.api_break_x_arm * 12; c['ivb'] = c.pfx_z * 12
c['pitch_type_original'] = c.pitch_type
c['dq_note'] = ''
NAMES = {'FF': '4-Seam Fastball', 'SI': 'Sinker', 'FC': 'Cutter', 'ST': 'Sweeper', 'CU': 'Curveball', 'FS': 'Split-Finger', 'SL': 'Slider'}


def pick(date, tag, cond):
    q = c[(c.game_date == date) & (c.pitch_type_original == tag) & cond(c)]
    assert len(q) == 1, (date, tag, len(q))
    return q.index[0]


decisions = [
    # (row, new tag, reason)
    (pick('2026-08-22', 'ST', lambda d: d.ivb < 0), 'CU',
     'Drops 3.1 in where his sweeper rises 5.5. Spin rate 2,637 sits with his curveball (2,679), not his sweeper (2,532).'),
    (pick('2026-05-24', 'SL', lambda d: d.release_speed > 0), 'ST',
     'Speed, spin rate, spin axis and arm angle all match his sweeper. Movement says the pitch was not finished, so it stays a sweeper.'),
    (pick('2026-05-30', 'SI', lambda d: d.ivb > 14), 'FF',
     '16.1 in of ride is a four-seam shape (15.2) and far from his sinker (9.2). Its spin axis read 276 degrees in the game with broken spin readings, so the axis is blanked.'),
    (pick('2026-05-01', 'FF', lambda d: d.hb > 18), 'SI',
     '19.0 in of run and 9.5 in of ride is his sinker shape. The park recorded no spin that day, so the classifier had less to work with.'),
]
for idx, new, why in decisions:
    c.loc[idx, 'pitch_type'] = new
    c.loc[idx, 'pitch_name'] = NAMES[new]
    c.loc[idx, 'dq_note'] = f'Retagged {c.loc[idx, "pitch_type_original"]} to {new}. ' + why
idx_si = decisions[2][0]
c.loc[idx_si, 'spin_axis'] = np.nan
for idx in c[(c.game_date == '2024-05-17') & (c.pitch_type_original == 'FC')].index:
    c.loc[idx, 'dq_note'] = 'Kept as cutter. Spin axis (201 to 207) and ride (about 9 in) separate it from his 2024 slider (168, 4.3 in).'

# spin coverage and bad readings
c.loc[(c.game_date == '2026-05-01') & c.dq_pitch_metrics_ok, 'dq_note'] = c.loc[(c.game_date == '2026-05-01') & c.dq_pitch_metrics_ok, 'dq_note'].where(
    lambda s: s != '', 'No spin recorded at the park. Movement kept, spin left out.')
c['dq_spin_ok'] = c.dq_pitch_metrics_ok & c.release_spin_rate.notna()
c['dq_movement_low_confidence'] = c.game_date.eq('2026-05-01')

# batted-ball rules that match the published figures
c['dq_bbe'] = c.description.eq('hit_into_play') & c.bb_type.notna()
c['dq_bunt'] = c.des.str.contains('bunt', case=False, na=False) & c.dq_bbe

out = c.drop(columns=['hb', 'ivb'])
out.to_csv(OUT + 'scott_statcast_reconciled.csv', index=False)

# verify
for y in (2024, 2026):
    b = c[(c.game_year == y) & c.dq_bbe]
    nb = b[~b.dq_bunt]
    print(y, 'BBE', len(b), 'barrel', round((b.launch_speed_angle == 6).mean() * 100, 2), 'hard', round((b.launch_speed >= 95).mean() * 100, 2),
          'GB', round((b.bb_type == 'ground_ball').mean() * 100, 2), 'avg EV no bunts', round(nb.launch_speed.mean(), 2))
print(c[c.dq_note.str.startswith(('Retagged', 'Kept'))][['game_date', 'pitch_type_original', 'pitch_type', 'dq_note']].to_string())
print(c.groupby(['game_year', 'pitch_type']).size().unstack(0))
