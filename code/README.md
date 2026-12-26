# Code

Python and SQL behind three projects on the site. Every script was rerun before publishing, and the output matched the figures shown on the site.

```
pip install -r requirements.txt
```

## montreal-study/

Everything behind *Sacré Bleu! Where Are the Expos?*, the Montreal expansion study, from the Lahman load to the Excel model. Run the scripts in this order.

| Script | What it does |
|---|---|
| `load_lahman.py` | Loads the teams, salaries, homegames and parks tables from the Lahman MySQL dump into SQLite |
| `expos_analysis.py` | Expos attendance and payroll by season and era, plus the post-1994 regression on 358 NL team-seasons |
| `expansion_curves.py` | Attendance paths for the 1993 and 1998 expansion clubs and for 20 clubs that opened new ballparks |
| `market_model.py` | Montreal against MLB metros and the five other candidates, the scorecard and 100,000 random weightings |
| `forbes_multiples.py` | Forbes 2026 values and value-to-revenue multiples |
| `benchmarks.py` | Every reported revenue and cost benchmark behind the model, each with its source, plus the non-player cost table |
| `finance_model.py` | The ten-season financial model, scenarios, currency test and owner-return test |
| `build_db.py` | Collects every table into `montreal.sqlite` |
| `queries.sql` and `sql_checks.py` | Seven SQL queries behind figures in the report |
| `charts.py` | The nine charts in the report |
| `build_excel.py` | Builds the Excel model with openpyxl, with live formulas, data validation and charts |

**Data.** Download `updated-lahman-mysql.sql` from [WebucatorTraining/lahman-baseball-mysql](https://github.com/WebucatorTraining/lahman-baseball-mysql) and save it as `montreal-study/data/lahman.sql`. The folder already holds `montreal.sqlite` with every derived table. Market, Forbes, ballpark and revenue benchmark figures are typed into the scripts with their sources.

## salary-floor/

Models behind *What MLB Clubs Spend Off the Field: A High Salary Floor, No Salary Cap*.

| Script | What it does |
|---|---|
| `models.py` | Payroll and wins regressions for 2006 to 2025 without 2020, title-team retention with 10,000 bootstrap resamples and the salary floor financing model |
| `change_model.py` | Year-to-year payroll and win changes, how payroll responds to winning, and a SQL summary of title-team retention |

**Data.** Download `payrolls_opening_day.csv`, `wins_by_season.csv` and `playoff_teams.csv` from the data folder of [markroepke/payroll_per_win](https://github.com/markroepke/payroll_per_win/tree/main/data) and save them in `salary-floor/data/`. The folder already holds `championship_cohorts.csv` (title-team roster counts for four leagues, 1995 to 2025) and `club_inputs_2026.csv` (2026 CBT payroll estimates and 2025 revenue by club). Results go to `salary-floor/output/`.

## statcast-audit/

A data quality audit of every regular-season pitch Christian Scott threw in 2024 and 2026, followed by a 2027 breakout case. Run the scripts in order.

| Script | What it does |
|---|---|
| `1_dq_checks.py` | First pass. Validation checks, innings rebuilt from the game state and an ID match against the Chadwick register |
| `2_reconcile.py` | Second pass. Pitch retags, blanked spin values and flags, with every original value kept beside the fix |
| `3_sql_checks.py` | Loads the clean file into SQLite and runs the duplicate, season total and spin gap queries |
| `4_breakout.py` | Builds the 2027 breakout case from the reconciled file |

**Data.** Export the pitch-level CSV for Christian Scott (2024 and 2026 regular seasons) from [Baseball Savant Statcast Search](https://baseballsavant.mlb.com/statcast_search) and save it as `statcast-audit/data/savant_data.csv`. Download the `people-*.csv` files from the [Chadwick Bureau register](https://github.com/chadwickbureau/register) into `statcast-audit/data/chadwick/`. Results go to `statcast-audit/output/`.

I designed each study, chose the data, set the checks and verified every number against its source. I used AI coding tools to write the scripts.
