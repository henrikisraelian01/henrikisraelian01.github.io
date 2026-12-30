# Code

Python, SQL, JavaScript and TypeScript behind nine projects. The player development platform and compliance tool have separate setup and test instructions.

## player-development-platform/

[Player Development 3.5](player-development-platform/) includes the prospect lab, pitch arsenal, bullpen study, model evaluations, data and printable plans. The [four cases](../reports/player-development/) pair recommendations with the outputs in [case_studies.json](player-development-platform/case_studies.json). Run [case_studies.py](player-development-platform/case_studies.py) in the platform folder to reproduce those calculations. The [project guide](player-development-platform/README.md) explains model limitations and how to rebuild the app.

## Original Python and SQL projects

Run these commands from the code folder for the seven research projects.

```
pip install -r requirements.txt     # exact versions the results were produced with
python get_data.py                  # every public input, from public GitHub repositories
python -m pytest                    # 109 tests. See REPRODUCE.md for what to expect
```

[REPRODUCE.md](REPRODUCE.md) walks through a full rebuild, project by project.

## mlb-roster-compliance/

The MLB Roster & Transaction Compliance Tool. A rule-card engine that checks roster moves against the 2022-26 Basic Agreement, loaded with all 5,202 players in the 30 organizations as of December 29, 2026. Every club's 40-man roster matches its MLB.com page. This project is JavaScript, so its tests run with Node instead of pytest.

| Folder | What it does |
|---|---|
| `src/engine/` | The 20 rule cards for roster limits, options, Rule 5, outrights, 10-and-5 rights, the injured list, service time and the tax |
| `src/app/` | The page, with the transaction check and the Excel 1-2-3 import and export |
| `scripts/` | Builds the player data from the raw files, the two Excel workbooks and the finished page, plus a check in a real browser |
| `tests/` | 305 tests. Unit tests for each rule, a full Mets audit and data checks on every club |

**Data.** Each club's FanGraphs RosterResource depth chart and MLB.com 40-man page are saved in `data/raw/` with the source and the date read. Run `node --test "tests/**/*.test.mjs"` from the folder. See its [README](mlb-roster-compliance/README.md) and [data dictionary](mlb-roster-compliance/docs/DATA_DICTIONARY.md).

## bullpen-targets/

The reliever model behind the Mets acquisition memo and the Reliever Targets page. It tests seven ways to predict a reliever's next season on 2024 to 2026 Statcast and Retrosheet data, then ranks every 2027 arbitration-eligible reliever as a trade target and prices each one with the Mets' tax rate.

| Script | What it does |
|---|---|
| `features.py` | Pitcher-season rates from a Statcast file, joined to Retrosheet's runs and innings |
| `reliever_model.py` | Chooses a predictor on 2024 to 2025, tests seven on 2025 to 2026 and refits the chosen one |
| `targets.py` | Projects 2027, joins the arbitration class and its salary estimates, and prices each reliever for the Mets |
| `tests/` | Pins the samples, the out-of-sample results and every figure in the memo |

**Data.** Three seasons of pitcher features ship in `data/`, so the model and tests run without a download. `python get_data.py --snapshot` fetches the Statcast copies to rebuild them. See its [README](bullpen-targets/README.md) and [data dictionary](bullpen-targets/DATA_DICTIONARY.md).

## arbitration/

The Arbitration Comparables Database. Every salary arbitration case from 2023 to 2026 and the full 2027 class, with platform and career statistics built from Retrosheet. A comparable-player finder follows the rules in Article VI(E) of the Basic Agreement and is backtested on the 2026 class.

| Script | What it does |
|---|---|
| `build_season_stats.py` | Season lines for every major leaguer from 2013 to 2026 from Retrosheet play-by-play, with holds rebuilt from the game state |
| `build_arb_db.py` | Reads the trackers, filings and projections, matches every name to a Retrosheet ID and writes `arbitration.sqlite` |
| `comps.py` | The comparable-player finder |
| `backtest.py` | Chooses the settings on 2025 and tests them on 2026 against MLB Trade Rumors' projections |
| `estimate_2027.py` | Comparable estimates and the comparables behind them for all 296 players in the 2027 class |
| `tests/` | Checks the database, the AP hearing records, the season lines against Lahman and Fox Sports, the backtest and the 2027 estimates |

**Data.** The folder ships the database, the season lines and every typed source file in `data/raw/`, so the finder and tests run without a download. `python get_data.py --retrosheet` fetches the 2013 to 2026 Retrosheet files from the [Chadwick Bureau mirror](https://github.com/chadwickbureau/retrosheet) for a full rebuild. See its [README](arbitration/README.md), [data dictionary](arbitration/DATA_DICTIONARY.md) and [sources](arbitration/SOURCES.md).

## payroll/

The Payroll and CBT Dashboard. Tax payroll and commitments for all 30 clubs from 2027 to 2030, contract detail through 2031 for five clubs, and the tax under three rule scenarios.

| Script | What it does |
|---|---|
| `cbt.py` | The tax calculator, with the thresholds, rates and repeat-payor rules of the 2022-26 agreement |
| `model.py` | The 30-club table and the five-club detail under each scenario |
| `tests/` | Reproduces the Dodgers' 2025 bill to the dollar and every figure on the dashboard and in the decision memos |

**Data.** Three typed files from FanGraphs RosterResource and the tax payor reports, each with its source and date. See its [README](payroll/README.md) and [data dictionary](payroll/DATA_DICTIONARY.md).

## statcast-league/

The Christian Scott audit rebuilt to run on every pitcher in a season. It flags spin outages by park, pitch tags the movement doesn't support and outing-level shifts, and it gives each shift a verdict. It also separates park-wide tracking shifts from real changes in a pitcher. It has run on all 714,114 pitches of the 2026 regular season (`run_full_season.py`), and `retro_xcheck.py` lines up every plate appearance with Retrosheet to confirm or explain each finding. Savant's full export runs in Google Colab with `statcast_league_audit.ipynb`. On Scott's file it gives the same answers as the hand-built audit. See its [README](statcast-league/README.md) and [data dictionary](statcast-league/DATA_DICTIONARY.md).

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
| `tests/` | Checks the shipped database and rebuilds the whole study, then compares every headline number with the report |

**Data.** `python get_data.py` downloads `updated-lahman-mysql.sql` from [WebucatorTraining/lahman-baseball-mysql](https://github.com/WebucatorTraining/lahman-baseball-mysql) to `montreal-study/data/lahman.sql`. The folder already holds `montreal.sqlite` with every derived table. Market, Forbes, ballpark and revenue benchmark figures are typed into the scripts with their sources. Every table is defined in [DATA_DICTIONARY.md](montreal-study/DATA_DICTIONARY.md).

## salary-floor/

Models behind *What MLB Clubs Spend Off the Field: A High Salary Floor, No Salary Cap*.

| Script | What it does |
|---|---|
| `models.py` | Payroll and wins regressions for 2006 to 2025 without 2020, title-team retention with 10,000 bootstrap resamples and the salary floor financing model |
| `change_model.py` | Year-to-year payroll and win changes, how payroll responds to winning, and a SQL summary of title-team retention |
| `tests/` | Reruns both scripts and checks the regression, payroll groups and retention figures against the paper |

**Data.** `python get_data.py` downloads `payrolls_opening_day.csv`, `wins_by_season.csv` and `playoff_teams.csv` from [markroepke/payroll_per_win](https://github.com/markroepke/payroll_per_win/tree/main/data) into `salary-floor/data/`. The folder already holds `championship_cohorts.csv` (title-team roster counts for four leagues, 1995 to 2025) and `club_inputs_2026.csv` (2026 CBT payroll estimates and 2025 revenue by club), plus `mlb_evidence.sqlite`, the paper's 19-table evidence database. Results go to `salary-floor/output/`. See [DATA_DICTIONARY.md](salary-floor/DATA_DICTIONARY.md).

## statcast-audit/

A data quality audit of every regular-season pitch Christian Scott threw in 2024 and 2026, followed by a 2027 breakout case. Run the scripts in order.

| Script | What it does |
|---|---|
| `1_dq_checks.py` | First pass. Validation checks, innings rebuilt from the game state and an ID match against the Chadwick register |
| `2_reconcile.py` | Second pass. Pitch retags, blanked spin values and flags, with every original value kept beside the fix |
| `3_sql_checks.py` | Loads the clean file into SQLite and runs the duplicate, season total and spin gap queries |
| `4_breakout.py` | Builds the 2027 breakout case from the reconciled file |
| `tests/` | Reruns all four scripts and checks the issue log, the innings reconciliation, the retags and the published figures |

**Data.** Export the pitch-level CSV for Christian Scott (2024 and 2026 regular seasons) from [Baseball Savant Statcast Search](https://baseballsavant.mlb.com/statcast_search) and save it as `statcast-audit/data/savant_data.csv`. `python get_data.py` downloads the `people-*.csv` files from the [Chadwick Bureau register](https://github.com/chadwickbureau/register) into `statcast-audit/data/chadwick/`. Results go to `statcast-audit/output/`. See [DATA_DICTIONARY.md](statcast-audit/DATA_DICTIONARY.md).

I designed each study, chose the data, set the checks and verified every number against its source. I used AI coding tools to write the scripts.
