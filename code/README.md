# MLB Roster & Transaction Compliance Tool

A rule-card engine that checks MLB roster moves against the 2022-26 Basic Agreement, loaded with every player in all 30 organizations as of December 29, 2026. Open `dist/compliance.html` in any browser. It runs on its own with no server and no login.

I built the first version as a single-page demo (kept in `demo/MLB_Roster_Transaction_Compliance_Tool.html` as the standalone demo). This version splits the rules into tested modules and replaces the sample rosters with real ones.

## What is loaded

| | |
|---|---|
| Organizations | 30 of 30 |
| Players | 5,202 (MLB through the complex leagues) |
| On a 40-man roster | 1,192, matched to each club's MLB.com 40-man page |
| Data date | December 29, 2026 |

Every club's 40-man count matches MLB.com. Player levels, options, service time and Rule 5 dates come from FanGraphs RosterResource. The 2027 tax payroll for each club comes from the FanGraphs payroll breakdown, and the 2027 arbitration class comes from my arbitration database (MLB Trade Rumors projections and settlements). Each club's source links and read dates are shown under its roster in the app and are kept in the first line of every raw file in `data/raw/`.

## How the rules work

Each rule is a card with an ID, a severity, the dates it applies, a plain-English explanation, its exceptions and its sources. A move runs through every card that applies to it. A "violation" stops the move. A "decision" lets it go ahead but tells you someone has to make a call first. An "info" card is a note.

| ID | Rule | Severity |
|---|---|---|
| LCK-01 | Lockout transaction freeze | violation |
| ROS-01 | Active roster limit (26, 28 in September) | violation |
| ROS-02 | Active pitcher limit (13, 14 in September) | violation |
| ROS-03 | 40-man roster limit | violation |
| OPT-01 | Option years remaining | violation |
| OPT-02 | Five optional assignments per season | violation |
| OPT-03 | Consent to an option (5+ years of service) | violation |
| OPT-04 | Minimum stay after an option | violation |
| OPT-05 | When an option year is used (20 days) | info |
| OPT-06 | Out of options in the minors | decision |
| R5-01 | Rule 5 protection | decision |
| R5-02 | Rule 5 pick stays in the majors | violation |
| OUT-01 | Designation window | info |
| OUT-02 | Right to refuse an outright assignment | decision |
| VET-01 | 10-and-5 trade veto | decision |
| IL-01 | Injured list placement | violation |
| SVC-01 | Super Two | info |
| SVC-02 | Arbitration and free agency | info |
| CBT-01 | Competitive balance tax | info |
| CBT-02 | Draft pick penalty | decision |

The 2022-26 agreement expired December 1, 2026, and the owners locked out the players on December 2. On today's date the tool blocks every 40-man move under LCK-01. The date menu at the top lets you test spring training, the regular season or September 2027 on the assumption that a new deal keeps the 2022-26 rules. The 2027 tax thresholds use the same freeze assumption ($244M, $264M, $284M and $304M).

## The Excel 1-2-3 tab

1. Download every player in one workbook, or a blank template with the same columns.
2. Edit the Players sheet in Excel. Keep the headers as they are.
3. Upload it. Every row is checked before anything loads. If a required column is wrong, nothing loads and the report lists the row, the column, the value and the problem.

`dist/MLB_Roster_Compliance_Data.xlsx` and `dist/MLB_Roster_Compliance_Template.xlsx` are the same workbooks built ahead of time, with drop-downs on Level, On 40-man and Status. The column list is in `docs/DATA_DICTIONARY.md`.

## Rebuild and test

You need Node 18 or newer and Python 3 with `openpyxl`. The browser check also needs `playwright`.

```
python3 scripts/build_data.py        # raw files -> data/players.json, clubs.json, build_report.json
python3 scripts/build_workbook.py    # the two Excel files in dist/
node scripts/export_meta.mjs         # field and rule lists for the workbook
node scripts/build_app.mjs           # dist/compliance.html
node --test "tests/**/*.test.mjs"    # 305 tests
python3 scripts/browser_check.py     # 14 checks in a real browser
```

The tests are split three ways. Unit tests cover service time, Rule 5 eligibility, the tax brackets and every transaction type. The integration test audits the Mets roster from start to finish. The regression tests run on the real data for every club, checking that the 40-man count matches MLB.com, that service time and Rule 5 data are present, and that the engine's own Rule 5 year agrees with FanGraphs for at least 95% of each club's non-roster players. The browser check clicks through every club and tab, tests a blocked option and an allowed one, and runs a full Excel download and upload.

## Known limits of the data

- Service time and options remaining are FanGraphs estimates. MLB does not publish either.
- "Active (projected)" is FanGraphs' projected Opening Day roster, not an official active roster. There is no active roster during the offseason.
- FanGraphs lists LaMonte Wade Jr. and Anthony Banda on Arizona's projected roster, but neither is on the Diamondbacks' MLB.com 40-man. The app treats them as non-roster players.
- FanGraphs shows four veterans with service of Y.172 (Kiner-Falefa, Story, Hicks and Ohtani). A season is 172 days, so the build reads these as the next full year and logs a warning.
- Pittsburgh has two players named Jared Jones. The minor league first baseman is listed as "Jared Jones (1B)".
- The FanGraphs pages were read in sections, so a few low-minors players near a section break could be missing. Every 40-man player is accounted for.
- The Major League phase of the 2026 Rule 5 draft was postponed by the lockout, so no club has a Rule 5 pick to carry yet.

## Layout

```
src/engine/       rule cards and the logic behind them
src/validation/   column checks for uploads
src/app/          page template and app code
scripts/          data, workbook and page builds, plus the browser check
tests/            unit, integration and regression tests
data/raw/         source files for every club, each with its source line
data/             built player and club data
dist/             the finished page and Excel files
docs/             data dictionary
demo/             the original single-page version
```

This is a portfolio project for studying how the roster rules interact. It is not legal advice and it is not affiliated with MLB, the MLBPA or FanGraphs.
