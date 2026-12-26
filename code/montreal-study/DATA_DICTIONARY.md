# Data dictionary: Montreal expansion study

`data/montreal.sqlite` holds every table the report and the Excel model use. `build_db.py` writes it from the CSV files the other scripts produce. Money is in US dollars unless a column says otherwise.

## expos_seasons (36 rows, 1969 to 2004)

| Column | Meaning |
|---|---|
| `year`, `team` | Season and Lahman team code (MON) |
| `W`, `L`, `wpct` | Wins, losses and winning percentage |
| `Ghome`, `attendance` | Home dates and total home attendance (Lahman) |
| `apg` | Attendance per home date |
| `nl_apg` | National League attendance per home date that season |
| `rel_nl` | `apg` divided by `nl_apg`. Era figures in the report weight each season by its home dates |
| `nl_rank`, `nl_teams` | Rank in NL attendance (1 is highest) and the number of NL clubs |
| `park` | Home park |

## payroll_ranks (32 rows, 1985 to 2016)

| Column | Meaning |
|---|---|
| `year`, `team` | Season and team code (MON, then WAS) |
| `payroll` | Sum of Lahman salaries |
| `rank`, `teams` | Payroll rank (1 is highest) and number of clubs |
| `rel` | Payroll divided by the league average |

## curves (60 rows)

Seasons 1 to 10 for the six expansion clubs from 1977 to 1998. The model's attendance path uses the four from 1993 and 1998.

| Column | Meaning |
|---|---|
| `club`, `season`, `year` | Club and expansion year, season number, calendar year |
| `apg` | Attendance per home date |
| `rel` | `apg` divided by the MLB average per home date that year |
| `wpct` | Winning percentage |

## new_parks (219 rows)

Attendance before and after each new ballpark that opened from 1991 to 2012, for 20 clubs.

| Column | Meaning |
|---|---|
| `team`, `open` | Team code and the year the park opened |
| `k` | Seasons from the opening, from -3 to 7 |
| `rel` | Attendance relative to the MLB average that season |
| `idx` | `rel` divided by the club's average `rel` in the three seasons before the park opened |

## markets (6 rows) and mlb_markets (27 rows)

| Column | Meaning |
|---|---|
| `market`, `pop` | Metro area and population (Statistics Canada 2025 for Montreal, U.S. Census 2025 estimates for the rest) |
| `cagr` | Annual population growth, percent |
| `big4` | Teams from the NFL, NBA and NHL already in the market |
| `owner`, `funding`, `site` | Passan's readiness tests (ESPN, Sept. 8, 2026): 1 met, 0.5 partly met, 0 not met |
| `readiness` | Sum of the three tests |
| `nearest_park`, `nearest_km`, `second_park`, `second_km` | Two closest MLB parks and great-circle distance |
| `media_rank` | U.S. TV market rank (blank for Montreal) |
| `clubs`, `per_club` | In `mlb_markets`: MLB clubs in the metro and population per club |

## forbes_2026 (30 rows)

| Column | Meaning |
|---|---|
| `team`, `value_bn`, `revenue_m` | Forbes 2026 value (US$ billions) and 2025-season revenue (US$ millions) |
| `mult` | Value divided by revenue |

## cost_benchmark (10 rows)

The ten least valuable clubs in the Forbes 2026 list.

| Column | Meaning |
|---|---|
| `team`, `revenue`, `operating_income` | Forbes 2025-season revenue and operating income, US$ millions |
| `payroll_2025` | Final 2025 luxury-tax payroll, US$ millions (AP, December 2025) |
| `nonplayer` | Revenue minus operating income minus payroll. The median, $159.1 million, is the model's non-player cost |

## exhibitions (6 rows)

| Column | Meaning |
|---|---|
| `year`, `opponent` | Blue Jays exhibition games at Olympic Stadium, 2014 to 2019 |
| `game1`, `game2`, `total` | Attendance per game and for the series |
| `source` | Where each figure comes from |

## Results files

| File | What it holds |
|---|---|
| `expos_results.json` | Era averages, payroll ranks and the post-1994 regression (`post94_model`: 358 NL team-seasons, a 41 percent gap with a 95 percent interval of 34 to 48 percent) |
| `market_results.json` | Market ranks, the scorecard and the 100,000-weighting Monte Carlo |
| `benchmarks.json` | Every reported benchmark behind the financial model, each with its source in `benchmarks.py` |
| `finance_results.json` | The ten-season projection for each scenario, the currency test and the owner-return test |
| `Montreal_MLB_Expansion_Model.xlsx` | The same model with live formulas. The Inputs sheet holds every benchmark with its source |
