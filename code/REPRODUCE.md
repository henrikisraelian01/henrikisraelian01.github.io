# Reproducing my results

Use the project-specific instructions below for Player Development 3.5 and [roster compliance](mlb-roster-compliance/). The numbered sections cover the seven original research projects.

## Player Development 3.5

In a fresh Python 3.13 environment, from the repository root, run the following commands.

```sh
cd code/player-development-platform
python -m pip install -r requirements.txt
python audit_participation.py
python case_studies.py
python -m unittest test_arsenal test_study test_prospects test_development
python -m playwright install chromium
python test_browser.py
```

The Python suite has 89 tests. The [participation audit](player-development-platform/data/prospects/participation_audit.json) reconciles the raw season totals, held-out metrics and current estimates. The project guide records the separate environment used for the participation refit. The browser suite checks the bundled pages. The case script regenerates [the numerical inputs](player-development-platform/case_studies.json) for the four PDF reports. Additional reporting and sources are cited in the PDFs. See the [project guide](player-development-platform/README.md) for model training, limitations and the React build. Use a separate environment for the numbered sections.

## 1. Set up

You need Python 3.13. The league audit's tests also pass on pandas 2.2.3, in case your environment ships an older pandas.

```
git clone https://github.com/henrikisraelian01/henrikisraelian01.github.io
cd henrikisraelian01.github.io/code
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

`requirements.txt` pins the exact package versions the published results were produced with.

## 2. Download the public inputs

```
python get_data.py
```

This fetches three things from public GitHub repositories:

- the Lahman database dump for the Montreal study
- three payroll and wins files for the salary floor models
- the Chadwick player register for the Statcast audits

The arbitration, payroll and reliever projects need no download. To rebuild the arbitration database from raw play-by-play, run `python get_data.py --retrosheet` (about 400 MB, needs git) and build the [Chadwick tools](https://github.com/chadwickbureau/chadwick).

The full-season Statcast audit and the reliever model read public copies of Baseball Savant's 2024 to 2026 exports. `python get_data.py --snapshot` downloads them (about 130 MB, needs git), pinned to one commit and checked against their published SHA-256 checksums.

The Christian Scott pitch file comes from Baseball Savant. Either export it from [Statcast Search](https://baseballsavant.mlb.com/statcast_search) or run `python get_data.py --savant`, which needs `pip install pybaseball==2.2.7`. Savant revises data from time to time. If it has backfilled the missing spin from his May 1, 2026 start, the tests will say so.

## 3. Run the tests

```
python -m pytest
```

| What you have | What you should see |
|---|---|
| Every input: the Savant file, the Statcast copies, the Retrosheet files and the Chadwick tools | 109 passed |
| `python get_data.py --snapshot` on top of the default downloads | 97 passed, 12 skipped. Ten Statcast tests need Scott's pitches and two arbitration tests rebuild from Retrosheet |
| The default downloads from `python get_data.py` | 95 passed, 14 skipped. The other two rerun the full 2026 season and rebuild the reliever features |
| No downloads at all | 86 passed, 23 skipped. Each skip says which file it needs |

For the two arbitration rebuilds, point the tests at the files: `RETROSHEET=arbitration/data/retrosheet CHADWICK_BIN=/path/to/chadwick/bin python -m pytest`.

## 4. Run each project

| Project | Commands, in order | Key results |
|---|---|---|
| Montreal study | `cd montreal-study`, then `python load_lahman.py`, `python expos_analysis.py`, `python expansion_curves.py`, `python market_model.py`, `python forbes_multiples.py`, `python benchmarks.py`, `python finance_model.py`, `python build_db.py`, `python sql_checks.py`, `python charts.py` and `python build_excel.py` | 41 percent post-1994 attendance gap over 358 NL team-seasons, a base-case outlay of $4,265.8 million and $117 million in season-four operating income |
| Salary floor models | `cd salary-floor`, then `python models.py` and `python change_model.py` | 10.09 wins per unit of log relative payroll (6.47 to 13.71) over 570 team-seasons, about 7.0 wins from doubling payroll |
| Scott audit | `cd statcast-audit`, then `python 1_dq_checks.py`, `python 2_reconcile.py`, `python 3_sql_checks.py` and `python 4_breakout.py` | 2,753 pitches, 16 logged checks plus DQ-17, and 110.0 innings matched to the official line |
| League audit | `cd statcast-league`, then `python fetch_snapshot.py` and `python run_full_season.py`. Savant's full export runs in the Colab notebook | 714,114 pitches in 2,429 games, every game and final score matched to Retrosheet, and the same answers as the Scott audit on his file |
| Reliever model | `cd bullpen-targets`, then `python reliever_model.py` and `python targets.py` | On the 2025 to 2026 test, a .26 correlation with next-season wOBA for the skills model against .08 for ERA, and Justin Slaten at about 2.6 runs saved for $2.42 million of Mets cost |
| Arbitration database | `cd arbitration`, then `python backtest.py` and `python estimate_2027.py`. For a full rebuild, first `python build_season_stats.py 2013 2026` and `python build_arb_db.py` | 878 cases, 296 players in the 2027 class, and a 2026 backtest where the blend lands within 10% for 60.3 percent of 204 salaries |
| Payroll and CBT | `cd payroll`, then `python model.py` | $501.8 million in 2027 tax from eight clubs with the 2026 lines held flat, and the Dodgers' 2025 bill of $169,375,768 to the dollar |

## 5. Check the Excel model

The Montreal workbook uses live formulas. I recalculated it and compared every scenario with the Python model, and they matched in all three. To repeat the check, open the workbook and switch the scenario in cell B5 of the Inputs sheet. Then compare the Projection and Returns sheets with `finance_results.json`.

## How I build and check this work

I design each study, choose the data and decide which checks it needs. I use AI coding tools to write the scripts. Then I check the output against the sources and rerun everything from a clean copy. The tests in this folder are the last step, and they pin each published number so it can't change without someone noticing.
