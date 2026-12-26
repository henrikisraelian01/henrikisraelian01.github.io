# Code

Python and SQL behind two projects on the site. Every script was rerun before publishing, and the output matched the figures shown on the site.

```
pip install -r requirements.txt
```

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

The code was written with AI coding tools. The research design, the checks, the verdicts on each flag and the conclusions are mine.
