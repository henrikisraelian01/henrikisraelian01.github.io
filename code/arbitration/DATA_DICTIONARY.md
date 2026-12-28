# Data dictionary: arbitration comparables database

Money is in US$ millions unless a column says otherwise. Service time is written the way MLB writes it, so 4.155 means four years and 155 days (172 days make a year).

## data/raw/ (typed from the sources, one row per line, fields split by `|`)

| File | Fields | Source |
|---|---|---|
| `tracker_YYYY.txt` (2023 to 2026) | club, player, service, outcome | MLB Trade Rumors' arbitration tracker for that winter. The outcome is a salary (`$5.2MM`, `$900K`), `FILED` for players who exchanged figures, or a tag: `EXTENSION`, `MULTIYEAR`, `SPLIT` (with MLB and minor league salaries), `OPTION` (club option exercised) or `UNKNOWN` (terms never reported) |
| `filings.txt` | season, player, player_figure, club_figure, resolution, final_salary, terms, source code | Every player who exchanged figures. The resolution is `player_won`, `club_won`, `settled` or `multiyear`. The source code maps to a URL in `build_arb_db.py` (`FILING_URL`) |
| `projections_2027.txt` | club, player, service, MLBTR projection, note | MLB Trade Rumors, "Projected Arbitration Salaries For 2027," Oct. 2, 2026 |
| `projections_2026.txt` | club, player, service, MLBTR projection | MLB Trade Rumors, "Projected Arbitration Salaries For 2026," Oct. 6, 2025. Used only to score the backtest |
| `class_moves_2027.txt` | player, status, new club, salary, terms, date, source key | Every reported change to a 2027 class player between Oct. 2 and Dec. 27, 2026. The status is `settled` (one-year deal), `extended` (multi-year deal), `option` (club option exercised), `non_tendered`, `removed` (designated, released or not listed by his club at the tender deadline) or `traded` |
| `class_moves_sources.txt` | key, publisher, title, date, URL | The source behind each key in `class_moves_2027.txt` |

Each file's first lines name its source and the date it was read.

## data/seasons/

`stats_YYYY.csv` holds one row per player per season from 2013 to 2026, built by `build_season_stats.py` from Retrosheet. `stats_YYYY_by_team.csv` splits the same lines by club and adds `TEAM_ID`.

| Column | Meaning |
|---|---|
| `PLAYER_ID` | Retrosheet player ID |
| `SEASON` | Season |
| `B_G`, `B_PA`, `B_AB`, `B_R`, `B_H`, `B_2B`, `B_3B`, `B_HR`, `B_RBI`, `B_BB`, `B_IBB`, `B_SO`, `B_HP`, `B_SH`, `B_SF`, `B_SB`, `B_CS`, `B_GDP` | Batting: games, plate appearances, at-bats, runs, hits, doubles, triples, home runs, RBIs, walks, intentional walks, strikeouts, hit by pitch, sacrifice bunts, sacrifice flies, steals, caught stealing, double plays grounded into |
| `P_G`, `P_GS`, `P_CG`, `P_SHO`, `P_GF`, `P_W`, `P_L`, `P_SV` | Pitching: games, starts, complete games, shutouts, games finished, wins, losses, saves |
| `P_OUT` | Outs recorded. Innings pitched are `P_OUT / 3` |
| `P_TBF`, `P_R`, `P_ER`, `P_H`, `P_HR`, `P_BB`, `P_IBB`, `P_SO`, `P_HP`, `P_WP` | Batters faced, runs, earned runs, hits, home runs, walks, intentional walks, strikeouts, hit batters, wild pitches |
| `F_P_G` to `F_RF_G`, `B_G_DH` | Games at each position, and games as designated hitter |
| `P_HLD` | Holds, rebuilt from the game state (Retrosheet does not record them). See `build_season_stats.py` for the rule |
| `TEAMS` | Clubs he played for that season, in order, joined by `/` |

## data/arbitration.sqlite

CSV copies of the two main tables are in `data/arbitration_cases.csv` and `data/eligible_2027.csv`.

### cases (878 rows, one per player per arbitration winter, 2023 to 2026)

| Column | Meaning |
|---|---|
| `season` | The salary year the case decided |
| `team`, `team_code` | Club name and its Retrosheet code |
| `player` | Name as MLB Trade Rumors wrote it |
| `service`, `service_class` | Service time on filing day, and its full years |
| `source` | The tracker the row came from |
| `salary` | The salary for that season. For a hearing it is the winning figure. For a multi-year deal it is the first year's salary |
| `kind` | `settled` (before the filing deadline), `settled_after_filing`, `hearing_player`, `hearing_club`, `multiyear`, `extension`, `split`, `option` or `unknown` |
| `terms` | Contract terms beyond the salary, such as options or the length of a multi-year deal |
| `player_figure`, `club_figure` | Exchanged figures, for players who filed |
| `outcome_source` | Link to the article that reports the outcome |
| `one_year` | 1 if the row is a plain one-year salary that can serve as a comparable |
| `retro_id`, `match` | Retrosheet ID and how it was found (`name`, or `manual` for the three Luis García Jr. rows) |
| `prior_arb_salary` | His salary in the previous winter's case, when that case is in the data and its terms were reported |
| `first_time` | 1 for his first case in the data, 0 for a repeat. Empty for 2023, the first year collected |
| `mlbtr_projection` | MLBTR's projection, for 2026 cases only |
| `role` | `H` hitter, `SP` starter or `RP` reliever. A pitcher has more career batters faced than plate appearances, so two-way players count as hitters. Starters started at least half their platform-season games (career games if he pitched fewer than five times) |
| `position` | For hitters, the position he played most in his career. For pitchers, the role |

### eligible_2027 (296 rows)

The same columns as `cases` where they apply, plus `note` from the MLBTR projection post. `first_time` is 0 when he has a 2023 to 2026 case in the data. The status columns come from `class_moves_2027.txt`:

| Column | Meaning |
|---|---|
| `status` | `tendered` (unsigned and headed for a 2027 negotiation, 210 players), `settled` (36), `extended` (5), `option` (3), `non_tendered` (27) or `removed` (15). A traded player keeps `tendered` unless he also signed |
| `current_team_code` | Retrosheet code of his club on Dec. 27, 2026. `team_code` stays the club MLBTR listed in October |
| `moved` | 1 if he changed clubs |
| `in_open_class` | 1 if he is still unsigned |
| `agreed_salary` | 2027 salary in US$ millions when reported. For an extension, the average annual value |
| `terms`, `status_date`, `status_source` | What the deal or move was, when, and the URL it comes from |

A player with no reported move was tendered and is unsigned. That is an assumption from the sources above, which cover every non-tender and pre-tender deal MLB Trade Rumors listed, the extensions and trades in ESPN's tracker and the 40-man removals in the Nyrdcast tracker.

### platform_stats and career_stats (1,174 rows each)

One row per player and case season, for every player in `cases` or `eligible_2027`. `platform_stats` holds the season before the case. `career_stats` sums every season from 2013 through the platform season and adds `seasons`, the number of seasons he appeared in. Columns are the same as in `data/seasons/`.

### unmatched_names

Names the matcher could not tie to a Retrosheet ID. It is empty.

## output/

| File | What it holds |
|---|---|
| `tuning_2025.csv` | Every pair of settings tried on the 2025 class, sorted best first |
| `backtest.json` | 2026 test results for the comparables, MLBTR and their average, overall and by role |
| `backtest_2026.csv` | Each 2026 one-year case with its actual salary, comparable estimate and MLBTR projection |
| `estimates_2027.csv` | Each 2027 player with his MLBTR projection, comparable estimate, blend, platform line and status as of Dec. 27, 2026 |
| `estimates_2027.json` | The same, plus each comparable's season, salary, prior salary, platform line and weight |
| `early_check_2027.json` | Class totals for all 296 players and for the 210 still unsigned, and the error of each method on the 21 settlements with a reported salary |

The error measures are the median absolute percent error, the share of cases within 10% and 25% of the actual salary, and the mean absolute error in US$ millions.

## tests/fixtures/

| File | What it holds |
|---|---|
| `fox_holds_2026_top25.csv` | Fox Sports' 2026 holds leaders with each player's Retrosheet ID |
| `lahman_2023_2025.csv` | Hits, home runs, RBIs, saves and outs for every player from the Lahman Baseball Database (CC BY-SA 3.0), summed across clubs |
