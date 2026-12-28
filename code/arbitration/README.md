# Arbitration comparables database

Every MLB salary arbitration case from 2023 to 2026 and the full 2027 class, each player matched to his Retrosheet ID with platform and career statistics. A comparable-player finder estimates each 2027 salary the way a panel would build its list of comparables. It is backtested on the 2026 class against MLB Trade Rumors' published projections.

The interactive version is on the site at [tools/arbitration.html](https://henrikisraelian01.github.io/tools/arbitration.html).

## What is here

| File | What it does |
|---|---|
| `build_season_stats.py` | Builds a season line for every major leaguer from 2013 to 2026 from Retrosheet play-by-play, with holds rebuilt from the game state |
| `build_arb_db.py` | Reads the trackers, filings and projections in `data/raw/`, matches each name to a Retrosheet ID and writes `data/arbitration.sqlite` |
| `comps.py` | The comparable-player finder |
| `backtest.py` | Chooses the finder's two settings on the 2025 class, then tests them on 2026 |
| `estimate_2027.py` | Comparable estimates for every player in the 2027 class, with the comparables behind each one |
| `tests/` | 18 tests. They check the database, the status of each 2027 player, the hearing records, the season lines against Lahman and Fox Sports, the backtest and the 2027 estimates |
| `DATA_DICTIONARY.md` | Every table, column and file |
| `SOURCES.md` | Every source, with the facts taken from it |

## Results

| 2026 one-year salaries, n = 204 | Median error | Within 10% | Within 25% | Average miss |
|---|---|---|---|---|
| Comparable players | 10.5% | 48.5% | 78.4% | $0.55M |
| MLB Trade Rumors model | 8.5% | 55.9% | 88.7% | $0.40M |
| Average of the two | 7.9% | 60.3% | 89.2% | $0.40M |

The finder trails MLBTR's model for hitters and starters and beats it for relievers (7.3% median error against 9.6%). The average of the two beats either one, so the 2027 table reports all three. For the full October list of 296 players, the totals are $982.6 million from MLBTR, $972.2 million from comparables and $977.4 million blended.

## What has happened since October

The class comes from MLBTR's Oct. 2 list, and a lot has changed. By Dec. 27, 36 players had settled for 2027, five had signed extensions (Mason Miller's six years and $83 million with the Padres is the biggest), three had club options picked up, 27 were non-tendered and 15 were taken off 40-man rosters. Fifteen changed clubs. Each move is in `data/raw/class_moves_2027.txt` with its source. The 210 players still unsigned add up to $777.3 million from MLBTR, $761.8 million from comparables and $769.6 million blended.

Twenty-one of the early settlements had a reported salary. Against them, the blend missed by a median of 4.6%, MLBTR by 5.7% and the comparables by 7.9%. MLBTR landed within 10% more often (71% against 62%). These are mostly role players near the non-tender line, so the sample is small and unusual.

## How the comparables are chosen

The rules come from Article VI(E) of the 2022-26 Basic Agreement.

- Panels weigh the platform season, the length and consistency of the career, past pay and comparable salaries (VI(E)(10)). For players under five years of service, they compare with players no more than one service class above.
- Only public statistics are admissible. Statcast and wearable data are not, so the finder uses traditional numbers only.
- Comparables come from the same role (hitter, starter or reliever) and the same service class. Repeat cases are matched to repeat cases and valued as a raise over last year's salary. First-time cases are valued on salary.
- Similarity is a weighted distance on platform and career statistics, scaled within each role. Hitters in a different position group get a small penalty.
- Older salaries move forward 2% a year. That rate and the number of comparables (three) were chosen on the 2025 class using only 2023 and 2024 cases. They were then frozen before the 2026 test.

## Checks on the data

- Hearing records match the Associated Press year-end counts: clubs 13-6 in 2023, players 9-6 in 2024, teams 5-4 in 2025 and players 8-4 in 2026.
- Hits, home runs, RBIs, saves and outs match the Lahman Baseball Database for every player in 2023, 2024 and 2025.
- Retrosheet has no holds, so they are rebuilt. Against Fox Sports' 2026 top 25 they match exactly for 14 players, and no player is off by more than two.
- Christian Scott's 2026 line (23 starts, 110.0 innings, 134 strikeouts, 47 walks) matches the Statcast audit on this site.
- Every case links to the article it came from.

## Run it

The shipped database and season lines are enough to rerun the finder, the backtest and the tests.

```
cd code
pip install -r requirements.txt
cd arbitration
python backtest.py
python estimate_2027.py
python -m pytest tests
```

To rebuild everything from the raw play-by-play, download the Retrosheet files and build the [Chadwick tools](https://github.com/chadwickbureau/chadwick).

```
python ../get_data.py --retrosheet
CHADWICK_BIN=/path/to/chadwick/bin python build_season_stats.py 2013 2026
python build_arb_db.py
RETROSHEET=data/retrosheet CHADWICK_BIN=/path/to/chadwick/bin python -m pytest tests   # adds the two rebuild tests
```

## Known limits

- 37 cases stay in the database but are left out of the comparables. Twenty are extensions or multi-year deals, four are split contracts and two are club options exercised in place of a hearing. None of those is a plain one-year salary.
- The other eleven are cases whose terms were never reported. Four 2024 and 2025 repeat cases have no prior salary because of that, so the finder values them on salary.
- When a player has no close comparable, such as a Super Two closer, the finder still returns its three nearest cases. Those estimates need a person to read the comparables.
- Peter Lambert is the only 2027 player with two comparables instead of three.

## Credits

The information used here was obtained free of charge from and is copyrighted by Retrosheet. Interested parties may contact Retrosheet at www.retrosheet.org. The Lahman check in `tests/fixtures/` uses the Lahman Baseball Database (version 2025, via the `Lahman` R package 14.0), licensed under CC BY-SA 3.0.

I designed the comparable rules, chose the data, set the checks and verified the results against the sources. I map out the logic in Python and SQL, and AI coding tools write most of the code.
