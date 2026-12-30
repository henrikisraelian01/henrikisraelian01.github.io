"""Store Baseball Savant Statcast Search exports for the lab's pitchers.

Usage:
    python import_savant.py SEVEN_PITCHERS.csv ELI_MORGAN.csv

The two files are the CSV downloads from baseballsavant.mlb.com/statcast_search described in the README.
The script checks that each file is a regular-season pitcher export for the expected pitchers and seasons,
keeps the columns the lab uses, writes compressed copies to data/arsenal/savant/ and records the SHA-256
of each original download in data/arsenal/savant/MANIFEST.json. It reads nothing from the network.
"""
import hashlib
import json
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent
OUT = ROOT / 'data' / 'arsenal' / 'savant'
KEEP = ['game_pk', 'game_date', 'game_year', 'game_type', 'home_team', 'away_team', 'pitcher', 'player_name', 'batter',
        'at_bat_number', 'pitch_number', 'pitch_type', 'pitch_name', 'balls', 'strikes', 'outs_when_up', 'inning', 'inning_topbot',
        'on_1b', 'on_2b', 'on_3b', 'p_throws', 'stand', 'release_speed', 'effective_speed', 'release_spin_rate', 'spin_axis',
        'release_pos_x', 'release_pos_y', 'release_pos_z', 'release_extension', 'arm_angle', 'pfx_x', 'pfx_z',
        'api_break_x_arm', 'api_break_z_with_gravity', 'vx0', 'vy0', 'vz0', 'ax', 'ay', 'az', 'plate_x', 'plate_z',
        'sz_top', 'sz_bot', 'zone', 'description', 'events', 'bb_type', 'launch_speed', 'launch_angle',
        'estimated_woba_using_speedangle', 'delta_run_exp', 'n_thruorder_pitcher', 'pitcher_days_since_prev_game']
FILES = {
    'seven_pitchers_2024_2026': dict(pitchers={681035, 686580, 668933, 678368, 672282, 623167, 684320}, years={2024, 2025, 2026},
                                     query='Pitchers: Scott, Slaten, Ashcraft, Bellozo, Detmers, Flexen, Rodriguez. Seasons 2024-2026. Regular season.'),
    'eli_morgan_2021_2022': dict(pitchers={669212}, years={2021, 2022},
                                 query='Pitcher: Eli Morgan. Seasons 2021-2022. Regular season.'),
}
SAVANT_ROW_CAP = 25000


def sha256(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 20), b''):
            h.update(chunk)
    return h.hexdigest()


def main(paths):
    if len(paths) != 2:
        sys.exit(__doc__)
    OUT.mkdir(parents=True, exist_ok=True)
    manifest = {}
    for (name, spec), path in zip(FILES.items(), map(Path, paths)):
        d = pd.read_csv(path, low_memory=False)
        missing = [c for c in KEEP if c not in d.columns]
        if missing:
            sys.exit(f'{path.name}: missing columns {missing}')
        if set(d.pitcher.unique()) != spec['pitchers']:
            sys.exit(f'{path.name}: expected pitchers {sorted(spec["pitchers"])}, found {sorted(d.pitcher.unique())}')
        if set(d.game_year.unique()) != spec['years'] or set(d.game_type.unique()) != {'R'}:
            sys.exit(f'{path.name}: expected regular-season {sorted(spec["years"])}')
        if len(d) >= SAVANT_ROW_CAP:
            sys.exit(f'{path.name}: {len(d)} rows reaches Savant\'s download cap, so the export may be cut off')
        if d.duplicated(['game_pk', 'at_bat_number', 'pitch_number']).any():
            sys.exit(f'{path.name}: duplicate pitches')
        d = d[KEEP].sort_values(['pitcher', 'game_date', 'game_pk', 'at_bat_number', 'pitch_number'])
        target = OUT / f'{name}.csv.gz'
        d.to_csv(target, index=False, compression={'method': 'gzip', 'mtime': 0})
        manifest[name] = dict(file=target.name, original_name=path.name, original_sha256=sha256(path), rows=int(len(d)),
                              pitchers=sorted(int(x) for x in spec['pitchers']), seasons=sorted(spec['years']), query=spec['query'],
                              source='https://baseballsavant.mlb.com/statcast_search', downloaded='2026-12-30',
                              stored_sha256=sha256(target))
        print(name, len(d), 'rows')
    (OUT / 'MANIFEST.json').write_text(json.dumps(manifest, indent=1))


if __name__ == '__main__':
    main(sys.argv[1:])
