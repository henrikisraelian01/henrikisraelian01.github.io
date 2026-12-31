# Player Development 3.5
## Player development planning and decision support

Version 3.5 turns the prospect lab from an evaluation tool into a planning tool. Every 2026 minor leaguer now has a 2027 development plan with measurable benchmarks and a timeline, a simulator for development scenarios, next-season risk and breakout estimates, and historical pathways. Each club has a depth chart and a printable report. Every new model, flag and benchmark is tested on past seasons, and the Validation page shows the results, including the one rule that failed and was rewritten.

## Portfolio edition

[Open the platform](https://henrikisraelian01.github.io/tools/player-development.html) · [Prospect lab](https://henrikisraelian01.github.io/tools/prospect-lab.html) · [Four case studies](https://henrikisraelian01.github.io/#case-studies)

The 2026 snapshot has 7,891 profiles for 7,883 individual players. Eight players have both a hitting and a pitching record. The public pages include a correction to next-season participation and the historical paths that use it.

### What counts as participation

For each player and season, I count a recorded game, plate appearance or batter faced in MLB or affiliated minor league baseball. The four MLB Stats API season files are checked against their SHA-256 hashes. The count uses player ID and season before applying role or playing-time filters for performance analysis. A pinch runner with no plate appearances still counts. Players who change roles, teams or levels count once per season. The highest recorded level determines the historical path, with MLB taking precedence. The Mexican League, unidentified players and rows with no evidence of play are excluded.

**No recorded appearance** means the four files have no such record in the following season. The data cannot say whether a player was released, injured or still under contract. The internal key `exit` is retained for compatibility. Club CSVs use `p_no_recorded_appearance` for this probability, expressed from 0 to 1. The cancelled 2020 minor league season leaves 2019 snapshots without a comparable next-season outcome. The 2026 snapshots have no follow-up yet. Neither is labeled an absence.

### Participation audit

The [audit](data/prospects/participation_audit.json) counts 169,952 distinct player-seasons from 284,165 source rows, 219 more than the filtered count. Of the 124 model labels corrected, 108 have at least one plate appearance or batter faced. Another 16 have a recorded game alone. The two models use separate hitter and pitcher snapshots.

| Group | Training corrections, 2006–16 | Validation corrections, 2017–18 | Test corrections, 2021–25 | Total | 2026 profiles scored |
| --- | ---: | ---: | ---: | ---: | ---: |
| Hitters | 58 | 6 | 24 | 88 | 3,159 |
| Pitchers | 32 | 3 | 1 | 36 | 3,962 |

The [validation results](data/prospects/development_evaluation.json) compare each refit with a level-and-age model using the same corrected outcomes. Training stops in 2016. The test reuses the original 2021–2025 time split, with no change to model settings. These are held-out seasons, although the split has been reviewed before. Each confidence interval resamples players 1,000 times, keeping a player's seasons together.

| Group | No appearance in test | AUC, baseline / model | Log loss, baseline / model | 95% interval for log loss improvement | Brier score, baseline / model |
| --- | ---: | ---: | ---: | ---: | ---: |
| Hitters | 3,767 of 16,778 | .6997 / .8414 | .48932 / .39894 | .08430 to .09659 | .15914 / .12750 |
| Pitchers | 5,545 of 20,053 | .6696 / .7784 | .55437 / .49431 | .05442 to .06534 | .18580 / .16074 |

The hitter model predicted 19.0% on average against 22.5% observed. The pitcher model predicted 31.9% against 27.7% observed. Use the probabilities as estimates with those calibration limits in mind. After evaluation, the live models were fit on all eligible snapshots with follow-up, 58,964 hitter seasons and 65,740 pitcher seasons. No 2027 results are available to evaluate the live forecasts.

The recalculation also updates the historical pathways, comparable players’ paths and the starter workload test. The workload finding remains inconclusive. The other readiness, decline and breakout estimates are unchanged. The participation refit uses the environment recorded in `dev.participation_versions` in the payload. The original readiness and tree comparison outputs retain their build versions in `meta.versions`.

### Case studies

Run `python case_studies.py` from this directory with the platform dependencies installed. It reads the prospect and pitch data and recreates [case_studies.json](case_studies.json). The PDFs also include separately sourced roster and scouting context.

- [Cleveland • Ryan Cesarini and a Triple-A assignment](../../reports/player-development/case-study-guardians-promotion-readiness.pdf)
- [Milwaukee • Brock Wilken and the case for another scouting look](../../reports/player-development/case-study-brewers-breakout-candidate.pdf)
- [New York Mets • Middle infield depth and roster decisions](../../reports/player-development/case-study-mets-middle-infield-depth.pdf)
- [Cincinnati • Graham Ashcraft and a rising walk rate](../../reports/player-development/case-study-reds-pitcher-regression-risk.pdf)

## What 3.5 adds

| Feature | What it does | How it is tested |
| --- | --- | --- |
| Development plans | Up to three objectives per player. Each is a benchmark (the 60th percentile of the level the plan is written for), the change needed, the sample at which to judge it, the historical chance of reaching it and what reaching it would do to the readiness estimate. Strengths to protect and questions for the staff come from the profile flags. | Players below a benchmark who reached it the next season are compared with similar players who did not, on reaching MLB within two seasons. |
| Development timelines | 2027 milestones: the likely assignment, the date of each first read (from the player's own pace and the sample where each rate starts to carry weight), mid-season and end-of-season reviews, and an MLB estimate from the model and from his comparables. | The samples come from the training-season reliability table. The dates are approximate and labeled as such. |
| Intervention simulator | Preset scenarios (for hitters, three fewer strikeout points, two more walk points, .030 more ISO, all three, or the same line one level up) applied to his real estimate, with how often players at his level actually made a change that large. The 3.4 sliders stay. | The change distributions come from 2006–2025 players who stayed at the same level in back-to-back seasons. |
| Depth charts | Each club's 2026 MLB players and minor leaguers by position and level, with screens for crowded positions and openings. | Screens are rules on 2026 data, stated on the page. They are a starting point, not roster decisions. |
| Historical pathways | Where 2006–2016 players at the same level, age for level and production tier were one, two and three seasons later, plus the paths of his six comparables. | Built only from seasons with complete follow-up. |
| Risk assessment | The chance of no recorded MLB or affiliated minor league appearance next season, and the chance his production falls. | Logistic models fit on 2006–2016, tuned on 2017–2018 and tested on 2021–2025, against a level-and-age rule. |
| Breakout candidates | The chance a player below the breakout line makes a large jump next season, and a list of candidates the readiness model rates low. | Same test design as the risk models. |
| Organizational reporting | A printable report for each club (rankings, top 15, depth screens, breakouts, decline watch, plans for the top 10) and a league report, each with a CSV. | Report figures come from the same functions as the views, and the browser tests check them. |
| Recommendation validation | A historical test of every development flag and every plan benchmark. | Flagged players against unflagged players at the same level, age for level and production tier, with 95% ranges from resampling players. |

## Test results

Next-season models, test seasons 2021–2025. AUC is the chance a player who reached the outcome is ranked above one who did not. "Top 50" counts how many of the 50 players each model rated highest in each test season reached the outcome.

| Group | Outcome | Test player-seasons | Rate | AUC, level + age | AUC, model | Top 50, level + age | Top 50, model |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Hitters | No recorded appearance next season | 16,778 | 22.5% | 0.700 | 0.841 | 66% | 83% |
| Hitters | Production falls next season | 3,669 | 39.3% | 0.571 | 0.807 | 54% | 91% |
| Hitters | Breaks out next season | 4,796 | 4.7% | 0.614 | 0.696 | 12% | 17% |
| Pitchers | No recorded appearance next season | 20,053 | 27.7% | 0.670 | 0.778 | 68% | 83% |
| Pitchers | Production falls next season | 2,732 | 36.9% | 0.539 | 0.770 | 45% | 81% |
| Pitchers | Breaks out next season | 4,927 | 4.2% | 0.660 | 0.688 | 12% | 15% |

Every model beat the simpler rule, and the 95% range of every gain in log loss sits above zero. The breakout models are the weakest, especially for pitchers, so the breakout list is a short list for scouts rather than a forecast. The live estimates come from models refit on every season with an outcome, 2021–2025 included.

Development flags: 22 of 24 tests hold up in past seasons, and none is contradicted. For example, hitters flagged for contact reached MLB within two seasons 2.4 points less often than similar unflagged hitters, and were still in the bottom quarter for contact the next season 49 points more often. Pitchers whose ERA ran 1.5 runs above their FIP saw their ERA fall 2.6 runs more than similar pitchers the next season. Two are not clear and are marked that way on profiles:

- "Power fell from 2025" failed its first test. Flagged hitters reached MLB 4.2 points more often (95% range +2.9 to +5.7), because most power drops came with a promotion to a tougher league. The rule now compares two seasons at the same level. The rewritten rule shows no clear link to reaching MLB (+0.5 points, −1.4 to +2.6), so it stays as a question for the staff.
- "Starter workload" shows no clear link to missing the next season.

Plan benchmarks: five of six hold up. Players who reached the benchmark the next season reached MLB more often than similar players who did not, for example by 5.7 points for hitters' isolated power and 6.8 points for pitchers' strikeout rate. The hitters' walk-rate benchmark is not clear (+1.1 points, −0.7 to +2.8).

## Other changes in 3.5

- Profiles add a risk and upside card, historical pathways and the historical test result under each flag.
- The risk models include MLB time in the season and before it, so players who spent most of 2026 in MLB are not mistaken for fringe minor leaguers with small samples.
- Profile flags and their historical test use one percentile routine, and a test checks that both give the same flags for every 2026 hitter.
- New links: `prospect-lab.html#plan-ID` opens a plan and `prospect-lab.html#depth-NYM` opens a depth chart. The platform's overview card adds a button for the selected player's 2027 plan.
- The portable file is `dist/player-development-3.5.html` (12.4 MB). The lab alone is 8.4 MB.

## Limits of the 3.5 tools

- Plans and the simulator hold the rest of a player's line fixed and move one rate at a time. Real changes come together, and the "all three" scenario has no historical frequency for that reason.
- Depth charts use 2026 season totals. Offseason trades, signings, injuries, contracts and 40-man roster status are not in the data.
- Timelines assume a season from early April to mid-September and the player's 2026 pace.
- The flag tests show association in past seasons, not that acting on a flag causes an improvement.

# 3.4.1 corrections

## What changed in 3.4.1

| Finding | What was done | Effect |
| --- | --- | --- |
| 131 players with earlier MLB appearances received a "reaches MLB within two seasons" estimate, although the model was trained only on players who had never appeared in MLB. | Every 2026 player is now scored under the same cohort rules the model was trained on, using the training code's own cohort function. Profiles say why an estimate is missing ("Reached MLB in 2023"). | 131 estimates removed. No other estimate was added or removed. |
| The sample-size constants that decide how far each rate is pulled toward average were estimated on every season, test seasons included. | The constants now come from 2006–2016 pairs only, the training seasons, and the holdout evaluation was rerun. The all-season constants are kept on the model page for comparison. | Test results barely moved (table below). The largest change in a 2026 estimate is 2.6 points. |
| Clubs were inferred from players who moved between teams. | Every 2026 full-season team now takes its club from MLB.com's Minor League teams by affiliate list, read Dec. 30, 2026 and stored in `data/milb/affiliates/`. Three teams carry 2027 names on that list (Scranton/Wilkes-Barre, Springfield and Wichita), and each rename is matched through its MLB.com or MiLB.com announcement. Each team now carries its parent club's MLBAM team ID. The build stops if any team is missing or listed at a different level. | The inferred match agrees on all 201 teams, so no player changed clubs. The inference stays as a cross-check. |
| 695 players have a 2026 line that combines more than one team, so the season totals can hide a change of club. | Players are flagged when any 2026 line combines teams (741, counting every level) or when their 2026 rows belong to two clubs (120). The board marks them, the profile explains which club he is listed with and why, the club table counts them, and the CSV has `line_combines_teams` and `clubs_2026`. | 767 players flagged. |
| A byte-identical rebuild failed elsewhere although the data were the same. | The page data were gzip-compressed, and zlib and zlib-ng produce different bytes for the same input. The data now go into the page as plain JSON, so the page no longer depends on the compression library. `requirements.txt` and `.python-version` pin the versions used, and the build records them on the method page. | The page is identical wherever it is rebuilt with the pinned versions. It is larger (7.5 MB, about 2.4 MB once a web server compresses it) and no longer needs the browser's decompression support. |
| Two-way players could be counted twice in club totals. | Records are keyed by player and type, so each of the eight two-way players keeps both records, each linking to the other. Club totals count each person once, with the higher of his two estimates. | Each club's expected sustained MLB players moved by less than 0.1. Expected MLB arrivals within two seasons fell by up to 2.1 players for a club, because the 131 removed estimates no longer count. |

Test results before and after the corrections (test seasons only):

| Group | Outcome | AUC 3.4 | AUC 3.4.1 | Log loss 3.4 | Log loss 3.4.1 |
| --- | --- | ---: | ---: | ---: | ---: |
| Hitters | Higher level next season | 0.7980 | 0.7982 | 0.5044 | 0.5042 |
| Hitters | MLB within two seasons | 0.9312 | 0.9313 | 0.1453 | 0.1452 |
| Hitters | Sustained MLB time | 0.9413 | 0.9414 | 0.1256 | 0.1255 |
| Pitchers | Higher level next season | 0.7834 | 0.7834 | 0.5088 | 0.5088 |
| Pitchers | MLB within two seasons | 0.9044 | 0.9045 | 0.1684 | 0.1683 |
| Pitchers | Sustained MLB time | 0.9251 | 0.9253 | 0.1173 | 0.1172 |

# 3.4 prospect development lab

Version 3.4 adds the minor leagues. The prospect development lab covers every 2026 minor leaguer in the 30 farm systems, 3,493 hitters and 4,398 pitchers, built from MLB Stats API season totals for 2006 to 2026. Each player has a profile with his path by level, season trends against league averages, league percentiles, age against each level, an MLB-equivalent line, six historical comparables, development priorities and three readiness estimates. The readiness model was fit on 2006–2016, tuned on 2017–2018 and tested once on 2021–2025 seasons it never saw.

## What's new in 3.4

- **Prospect lab** (`public/prospect-lab.html`), with eight views: player board, farm systems, player profile, compare, watchlist, what-if, readiness model, and method and checks.
- **Every 2026 minor leaguer.** 7,891 records for 7,883 players from 218,133 cleaned minor league rows (eight two-way players have a hitting and a pitching record). Each one carries his full minor league record since 2006, his MLB record and his 2026 club.
- **Promotion readiness model.** Three questions for hitters and for pitchers: does he play at a higher level next season, does he reach MLB within two seasons, and does he get sustained MLB time (300 plate appearances or 100 innings) within three. Each estimate has an 80% range and a breakdown of what moves it.
- **MLB-equivalent lines** for 2,525 players at High-A or above, from level factors fit on players who made the jump and tested as forecasts on 2021–2026 players.
- **Development priorities.** Fixed rules on each player's rates and percentiles produce "work on", "check" and "strength" items, each with the evidence behind it and the tracking or scouting check that would confirm it.
- **Front-office tools.** A farm system table and ladder for every club, a printable development plan for each player and a printable club summary, CSV downloads, a three-player compare view, six watchlists and a what-if panel that runs the model's own coefficients.
- **Platform.** A new **Prospect lab** tab and an overview card open the lab on the selected player's minor league profile (Scott, Slaten and Bazzana have one) or on the board. The portable file is now `dist/player-development-3.5.html`.

## Open the project

- Open `dist/player-development-3.5.html` for the platform, the bullpen study, the arsenal lab and the prospect lab in one offline file. No installation is required.
- Open `public/prospect-lab.html` or `public/arsenal-lab.html` to use either lab by itself. Both can go in the portfolio's `tools` folder.
- In the platform, use **Prospect lab** or **Pitch arsenal lab** in the tab row, or the cards on the overview.
- Links open a view directly: `prospect-lab.html#player-683953` opens Travis Bazzana, `prospect-lab.html#org-NYM` opens the Mets ladder and `prospect-lab.html#model` opens the model page. The player number is his MLBAM ID. For a two-way player, `#player-ID-h` or `#player-ID-p` picks the record. The arsenal lab keeps its links, for example `arsenal-lab.html#morgan-2022/release`.

## What the prospect lab shows

| View | Contents |
| --- | --- |
| Player board | Every 2026 hitter or pitcher, filtered by club, level and position and sorted by any readiness estimate, age for level, production or name. Shows his top-level line, age against the level and the three estimates. The list downloads as a CSV. |
| Farm systems | Expected MLB players by club, adding up each player's probability, and a ladder of each club's top players at every level with its affiliates. Prints a front-office summary. |
| Player profile | Readiness estimates with 80% ranges and historical base rates, what raises and lowers each estimate, development priorities, level by season, season trends against league averages, 2026 percentiles, age against each level, the MLB-equivalent line, changes from 2025, six comparables with what became of them and the full record. Prints a development plan. |
| Compare | Up to three hitters or three pitchers side by side, with readiness, percentiles and profile rows. |
| Watchlist | Moving fast, young for the level and producing, biggest gains and drops from 2025, ahead of the usual path, and producing but old for the level. By club or for all 30. |
| What-if | Change his level, age, playing time or any league-relative rate and see how the model's three estimates respond. |
| Readiness model | Test accuracy against two simpler rules and a boosted-tree check, calibration charts, results by level and season, historical base rates, the MLB translation factors and their test, and the sample-size table. |
| Method & checks | The data package with SHA-256 fingerprints, cleaning, how clubs were matched to affiliates, definitions, outside checks, limits and sources. |

## Data

The package `MiLB_MLB_Season_Leaderboards_2006-2026.zip` was collected from the public MLB Stats API (`https://statsapi.mlb.com/api/v1/stats`) on Dec. 30, 2026. FanGraphs' minor league CSV export needs a paid membership, so the API was used instead. It holds four files of regular-season totals, one row per player, season and level. They are stored gzip-compressed in `data/milb/`, with `MANIFEST.json` listing each original file's rows and SHA-256. The package's collection scripts and diagnostics are kept in `data/milb/source/` for provenance. They were not run in this build.

| File | Rows | Kept for the lab |
| --- | ---: | ---: |
| MiLB_hitting_2006-2026.csv | 119,854 | 100,971 |
| MiLB_pitching_2006-2026.csv | 125,848 | 117,162 |
| MLB_hitting_2006-2026.csv | 22,681 | all, for MLB outcomes and translations |
| MLB_pitching_2006-2026.csv | 15,782 | all, for MLB outcomes and translations |

Cleaning removes the Mexican League (the API lists it with Triple-A, but it has no MLB affiliates), rows with no plate appearances or batters faced, plate appearances by pitchers, mop-up innings by position players (under 50 batters faced at a level, unless he is listed as a pitcher or two-way player) and two pitching rows with no player ID. There was no 2020 minor league season.

The files name each player's team but not its parent club. Each 2026 full-season team takes its club from MLB.com's [Minor League teams by affiliate](https://mlb.com/milb/about/teams/by-affiliate) list (read Dec. 30, 2026), stored with the three 2027 renames and their sources in `data/milb/affiliates/`. Complex-league and Dominican Summer League teams carry the club's name. As a cross-check, the build also links full-season affiliates through players who played for two teams in 2026 and matches each level's 30 teams one to one with the 30 clubs (SciPy's linear assignment). That match agrees with MLB.com on all 201 teams.

## How the lab works

- **League-relative marks.** Each rate is divided by its own league's rate that season and multiplied by 100, so the Eastern League and the Southern League are separate baselines. Age for level is his age minus the playing-time-weighted average at his level that season.
- **Sample size.** Before the model uses a mark, it is pulled toward 100 by an amount set from year-to-year correlations at the same level. The constants come from 2006–2016 pairs only. For hitters' strikeout rate the half-weight point is 106 plate appearances. For batting average on balls in play it is 1,235.
- **Who is scored.** Players past MLB's rookie limits of 130 at-bats or 50 innings are treated as veterans and shown without estimates. Players who were already 23 in 2006 are kept out of model fitting, because their early careers are missing from the data. 2026 players are scored under the same rules as the training cohorts, so nobody who has appeared in MLB gets a "reaches MLB within two seasons" estimate.
- **Readiness model.** Six logistic regressions on level, age for level, playing time, the league-relative marks, position or role, years in pro ball and whether he moved up during the season, with level-by-age and level-by-production terms. The 80% range comes from the uncertainty in the fitted weights. The page recomputes every estimate from the stored weights and inputs and matches the build within 0.33 percentage points.
- **MLB translations.** Level factors come from players who reached MLB in the same or the next season, with players who had large samples at both stops counting for more. Translated rates are then pulled toward the MLB average by a share fit on 2006–2017 players. Factors from 2021 on are used where at least 30 players made the move.
- **Comparables.** The six nearest 2006–2018 players at the same level on age for level, playing time and the league-relative marks.
- **Development priorities.** Fixed rules on the 2026 percentiles and rates, with evidence rated strong (300 or more plate appearances or batters faced at his top level), moderate (150 to 299) or limited.

## Results

Test seasons the model never saw. AUC is the chance a player who reached the outcome is ranked above one who did not. Lower log loss is better. "Level + age" uses each level's historical rate by age for level.

| Group | Outcome | Test player-seasons | AUC, level + age | AUC, model | Log loss, level + age | Log loss, model | Lower by |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Hitters | Higher level next season | 15,780 | 0.690 | 0.798 | 0.586 | 0.504 | 14.0% |
| Hitters | MLB within two seasons | 12,544 | 0.873 | 0.931 | 0.187 | 0.145 | 22.3% |
| Hitters | Sustained MLB time | 10,403 | 0.888 | 0.941 | 0.162 | 0.125 | 22.8% |
| Pitchers | Higher level next season | 18,562 | 0.682 | 0.783 | 0.577 | 0.509 | 11.8% |
| Pitchers | MLB within two seasons | 14,568 | 0.864 | 0.904 | 0.197 | 0.168 | 14.4% |
| Pitchers | Sustained MLB time | 12,333 | 0.869 | 0.925 | 0.142 | 0.117 | 17.5% |

The 95% bootstrap range of every gain sits above zero. A boosted-tree model on the same inputs did about as well, so the simpler logistic model is used. The top tenth of hitters reached MLB a little more often than predicted, so the highest hitter estimates lean cautious.

Translated lines missed the next MLB season by less than the raw minor league rate for every rate tested, and by less than the MLB average for all nine. For hitters' strikeout rate the average miss was 3.8 points, against 5.1 for the raw rate and 5.2 for the MLB average.

By expected sustained MLB players, the deepest systems in the 2026 data are St. Louis (19.3), Milwaukee (17.8), Miami (17.2) and San Francisco (17.0). The Mets rank 14th (12.3). Their top estimates belong to A.J. Ewing, Jonathan Santucci and Jonah Tong.

## Checks

- 108 of 108 MLB pitching totals in the package match the Lahman figures behind the 3.2 bullpen study (12 pitcher seasons, nine counting stats each). Both sides are read again in the build.
- 126 of 126 MLB pitching totals match the Savant pitch-by-pitch exports used by the arsenal lab.
- All 120 full-season teams are on MLB.com's affiliate list at the level the data give them (117 by name, three through sourced 2027 renames), and the inferred club agrees on all 201 teams.
- The page's own recomputation of all 20,320 estimates matches the build within half a point.

## Limits

- Season totals only. There is no pitch tracking, batted-ball data, defense, injury history, draft position or scouting grade, and those decide many promotions.
- The model learns what clubs did, not what they should have done. Roster crunches, options and veterans ahead of a player all shape the outcome.
- Clubs are known for 2026 teams only. Season totals cannot show the order of moves for the 767 flagged players. League-relative marks take out league environment but not single-park effects.
- The 2021 reorganization of the minors and the 2023 MLB rule changes moved run scoring, and only part of that is captured by using factors from 2021 on.
- Estimates describe groups of similar players. Any one player can beat them or fall short.

## Files added or changed in 3.4

| File | Purpose |
| --- | --- |
| `data/milb/` | The four source files, gzip-compressed, with `MANIFEST.json` and the package's own scripts and diagnostics in `source/`. |
| `build_prospects.py` | Cleans the data, matches clubs, builds league context, fits and tests the models, builds translations, comparables, percentiles and priorities, and writes the page. |
| `data/prospects/` | `payload.json` (everything the page shows), `model_evaluation.json`, `translations.json`, `readiness_2026.csv`, `organizations_2026.csv` and `checks.json`. |
| `src/prospects.html`, `src/prospects.js`, `src/prospects.css` | The prospect lab page. |
| `public/prospect-lab.html` | The built lab, one self-contained file. |
| `data/milb/affiliates/` | 3.4.1: MLB.com's affiliate list as read on Dec. 30, 2026, and the three 2027 renames with their sources. |
| `requirements.txt`, `.python-version` | 3.4.1: the pinned versions used to build and test. |
| `development.py`, `src/development.js`, `test_development.py` | 3.5: the risk, breakout, pathway, benchmark, validation and depth chart code, the page code for the new views, and their tests. |
| `test_prospects.py` | 32 tests of the data, clubs, models, translations, player records, outside checks and page, including one for each 3.4.1 correction. |
| `test_browser.py` | Adds 21 checks of the prospect lab and its place in the platform. |
| `src/PlayerDevelopmentPlatform_v3_3.tsx`, `make_portable.py`, `package.json` | The new tab and overview card, the portable file and the version number. The source file keeps its 3.3 name so existing imports still work. |

## Reproduction

Use Python 3.13 with the versions in `requirements.txt` (`pip install -r requirements.txt`). Other versions run, but they can change the last digits of fitted values. The prospect build takes about three minutes.

To verify just the participation refit against the included outputs, use Python 3.12.16 with NumPy 2.3.5, pandas 2.2.3, SciPy 1.17.0 and scikit-learn 1.8.0. Run `python audit_participation.py`. It checks a second count from the raw files, rebuilds the validation and test scores, and verifies all 7,121 rounded predictions in the published payload. A full build in a different environment can change benchmark trees or the ordering of tied comparable players.

```sh
# Prospect lab: data, models and page
python build_prospects.py
python audit_participation.py
python case_studies.py
# Arsenal lab page from the included data
python build_arsenal.py
# Re-run the profile audit (add --apply to write corrections into the platform source)
python profile_audit.py
python -m unittest test_arsenal test_study test_prospects test_development
# Arsenal lab full rebuild from the pinned Statcast copy, checked by SHA-256
python build_arsenal.py --snapshot snapshot --download
# Browser tests (pip install playwright, then python -m playwright install chromium)
python test_browser.py
```

The platform uses Node 22 or newer. The Vite build, the TypeScript check and every test suite ran in this workspace with React 18.3.1, Lucide 0.468.0, Tailwind 3.4.19 and Vite 6.4.6.

```sh
npm install
npm test
npm run typecheck
npm run build
python make_portable.py
```

`npm run build` writes `dist/index.html`, `dist/assets/pdp.js` and `dist/assets/pdp.css`, and copies the three standalone pages and the license notice. `make_portable.py` combines them into `dist/player-development-3.5.html`. Deploy the contents of `dist` together when using the Vite version. The bundled licenses and the data notices are in `public/NOTICE.txt`, which the build copies to `dist`.

Test results for this release:

- 75 of 75 published-figure checks and 89 Python tests for data, models, the audit, the study, the prospect lab and the 3.5 planning tools (`test_development.py` has 20)
- 24 study page filter checks
- 54 platform tests, plus 160 checks of the profile audit and report flags
- 57 browser checks. They cover all 189 pitcher-season and view combinations in the arsenal lab, every prospect lab view and seven kinds of player profile, the CSV downloads, the printed report, tablet and phone widths and the platform tabs.

Rebuilding the portable file from a clean copy of the zip gives an identical file.

# 3.3.1 pitch arsenal lab

## What changed in 3.3.1

- **Savant exports for the lab's pitchers.** Christian Scott, Justin Slaten and the five 2025 rotation-to-relief pitchers now come from one Savant export for 2024 to 2026. Eli Morgan's 2021 and 2022 seasons come from a second export. Every one of the 22,052 pitches the export shares with the public league copy matches it on speed, spin, movement, location and exit velocity. The lab shows the few differences.
- **Release & spin view.** It shows where each pitch leaves the hand, plus extension, arm angle and approach angle. It also has a spin-axis clock that compares spin direction with how the pitch actually moved, consistency by pitch type and game-by-game release trends.
- **Eli Morgan, 2021 to 2022.** He is the sixth rotation-to-relief case. League comparisons start in 2024, so his seasons are shown without percentiles or league outlines, and the page says so.
- **Corrected profiles.** 100 stored values for Scott and Slaten were checked against their 2026 pitches. 41 were outside tolerance and were corrected, along with four usage values that moved when Scott's usage was rebased to 100%. None remain open. The old values are kept in the audit.
- **Report flags.** The coaching plan and executive memo now start with a data-check line. If any stored value still differs from the pitch data, both reports list it at the top and the Reports tab warns before export.
- **A stricter whiff model.** For each game, the fastball measures behind the non-fastball features now use only games already played. The model card adds five tests: pitchers the model never saw, a five-fold holdout by pitcher, calibration, a location-adjusted model and next-season prediction.
- **15 more published-figure checks**, for 75 in all. Eleven are horizontal movement figures from Savant's 2026 pitch pages for Scott and Slaten, and four are figures from a Metsmerized Online article on Scott.

## Using the arsenal lab

- In the platform, use **Pitch arsenal lab** in the tab row or **Open the lab** on the overview. On **Pitching & scenarios**, the note under the movement plot opens the audit for that pitcher.
- Links can open a pitcher and view directly, for example `arsenal-lab.html#morgan-2022/release`.
- **Coaching report** prints a one-page sheet for the pitcher and season on screen. **Download pitches** saves the pitch-level rows behind the current filters as a CSV, now with release, approach angle, spin axis and both whiff estimates.

## What the lab shows

| View | Contents |
| --- | --- |
| Arsenal | Usage, velocity, spin, movement, zone, chase, whiff, CSW, xwOBA on contact and run value by pitch. League percentile strips for velocity, induced vertical break, horizontal break and spin. Changes from the previous season. |
| Movement | Every pitch plotted by horizontal and induced vertical break, against the middle 50% and 90% of the league for that pitch type. A pitch-pair tool compares the gap between two pitches with the league median gap. |
| Locations | Smoothed location maps by pitch and outcome, with the average strike zone. |
| Game trends | Velocity, top velocity, movement or usage by game, with starts marked, and a game log. |
| Release & spin | Release point by pitch, against the previous season if there is one. Extension, height, side, arm angle and fastball approach angle. A table with release gap from the fastball, approach angle, total drop, perceived velocity, spin axis and movement axis. A spin-axis clock, a consistency table and game-by-game release measures. |
| Results & counts | Results by pitch, whiff rate with a 95% interval against the league rate, and pitch mix by count against each batter side. |
| Rotation to relief | The six transitions from the 3.2 study that the pitch files cover, with fastball velocity, FIP and pitch mix before and after. |
| Whiff model | Actual whiffs against the shape estimate and the shape-and-location estimate, a pitch design sandbox and a model card with six tests. |
| Method & checks | Both data sources and their hashes, the Savant cross-check, games and starts against Lahman, definitions, 75 published-figure checks, data integrity, measurement changes and the profile audit. |

The batter-side and count filters apply to the arsenal, movement, locations and results views. League comparisons, percentiles, release figures and season changes always use full seasons.

## Data

**The lab's eight pitchers.** These come from two CSV downloads from [Baseball Savant's Statcast Search](https://baseballsavant.mlb.com/statcast_search), regular season only, downloaded Dec. 30, 2026. `import_savant.py` checks each file, keeps the columns the lab uses and records the SHA-256 of the original download in `data/arsenal/savant/MANIFEST.json`.

| Export | Rows | SHA-256 of the download |
| --- | ---: | --- |
| Scott, Slaten, Ashcraft, Bellozo, Detmers, Flexen, Rodríguez, 2024–2026 | 22,107 | `d02ec5559c93317db18a2a8afddc0ce2b6bc5b4f64d1fec5342ec0c20604c603` |
| Eli Morgan, 2021–2022 | 2,431 | `8ebfc007e23fa6c92ebba9f71e1cc29c8a1bc9fa81033213fb468a5fab755b19` |

Savant caps a download at 25,000 rows, and the import refuses a file that reaches the cap. To repeat the downloads, go to Statcast Search and set Player Type to Pitcher. Add the pitchers, select the seasons and Regular Season, then click Search and the CSV download icon.

**League baselines.** These come from a public copy of Savant's export for 2024 to 2026 that Aidan Eichman committed to [aidaneichman/the-tell](https://github.com/aidaneichman/the-tell) (MIT License). The build uses commit `f1d8e962a8197c1aac154da84d50e201ced79ff2` and checks each file's SHA-256 before reading it.

| File | Rows | SHA-256 |
| --- | ---: | --- |
| `statcast_2024.csv.gz` | 709,227 | `54abb08b0dc61d4b6d2b084c2aca5b9726f8707a2ed4ba274fba509338d18e9f` |
| `statcast_2025.csv.gz` | 709,909 | `c1a90241f79a652830c172eeedfa1f4ae9322d372c44eaecfeaf56c8c307da06` |
| `statcast_2026.csv.gz` | 714,114 | `c7add063183c4354feb9fc28e42979e443454caf023a368e57fc80adb694d03d` |

The copy has no release fields, so release figures have no league comparison here.

**How the two sources compare.** Matched on game, plate appearance and pitch number, the export holds all 22,052 of the copy's pitches for these seven pitchers. Speed, spin, movement, location and exit velocity are identical on every one. The export has 55 more rows, all automatic balls and strikes where no pitch was thrown. Those include intentional walks, which now count in each pitcher's walks and plate appearances. One pitch type and three zones differ. Run values differ on most pitches, by 0.011 runs on average, which suggests Savant recalculated them after the copy was taken. The lab uses the export's values. The start rule gives the same starter as the full-league copy in all 569 games. Games and starts match the Lahman totals the 3.2 study used in all 12 study seasons.

## Definitions

- Horizontal break is `pfx_x` in inches, flipped for right-handers so positive numbers move toward the pitcher's arm side. Induced vertical break is `pfx_z` in inches.
- A whiff is a swinging strike, a blocked swinging strike, a foul tip, a bunted foul tip or a missed bunt, per swing. Scott's 2026 whiff rate comes out at 27.0%, the figure MLB.com published.
- Zone and chase use Statcast zones 1 to 9 and 11 to 14. CSW is called strikes plus whiffs per pitch. Put-away is strikeouts per two-strike pitch. Run value is from the pitcher's side.
- Release height and side are `release_pos_z` and `release_pos_x` in feet, with side flipped so the arm side is positive. Extension is `release_extension`. Arm angle is Savant's `arm_angle`, where 0° is sidearm and 90° is straight over the top.
- Approach angle is the angle at which the pitch enters the zone at the front of the plate. It is worked out from the Statcast trajectory (`vy0`, `vz0`, `ay`, `az` at 50 feet). Total drop is `api_break_z_with_gravity` in inches.
- Spin axis is Savant's `spin_axis`, where 180° is pure backspin. The movement axis is the same scale worked out from `pfx_x` and `pfx_z`. Both are shown as clock time from behind the pitcher. A large gap between them is possible evidence of seam-shifted wake. Measurement error in either axis can also produce one, so it needs further checking before anyone acts on it.
- A game counts as a start when the pitcher's first pitch opened a first-inning plate appearance with nobody out and the bases empty, and in the top of the first it was the game's first plate appearance.
- Savant's CSV documentation says plate location moved from the front of the plate to the middle in 2026, and 2026 strike zones are ABS zones. The lab notes this wherever locations are compared across years.

## Checks

- 75 of 75 published figures match. These include every average velocity, top velocity, spin rate, zone rate and horizontal movement figure on Savant's 2026 pages for Scott and Slaten. They also include Scott's 2026 strikeouts, walks, rates and pitch results from two MLB.com articles, and four Metsmerized Online figures for Scott's first four 2026 starts and his 2024 four-seamer. The full list with links is in the lab.
- 21 of 21 pitcher-seasons pass integrity checks. The checks cover duplicates, missing fields, out-of-range speed, spin, movement and release values, and one result per plate appearance.
- The total drop Savant's pages give for each of Scott's and Slaten's 2026 pitches is within an inch of the lab's figure, and a test checks this.

## Profile audit

The platform's 3.1 and 3.2 profiles stored a hand-entered 2026 pitching profile for Scott and Slaten. `profile_audit.py` compares each value with the same measure from his 2026 pitches. That covers 88 arsenal values and 12 season values (whiff, chase, ground-ball rate, four-seam velocity, four-seam IVB and extension). The original values are frozen in `data/arsenal/profile_values_3_2.json`.

| Pitcher | Checked | Outside tolerance | Corrected | Still open |
| --- | ---: | ---: | ---: | ---: |
| Christian Scott | 54 | 22 | 26 | 0 |
| Justin Slaten | 46 | 19 | 19 | 0 |

A few corrections and their sources:

- Scott's sweeper velocity went from 84.1 to 81.4 mph, Savant's published average.
- Slaten's four-seam horizontal break went from 7.8 to 1.6 inches. Savant's page says it moves about an inch.
- Scott's season whiff rate went from 28.9% to 27.0%, MLB.com's figure.

Scott's usage column was rebased so the six listed pitches still add to 100%. That moved four values that had been within tolerance. Corrections built on few pitches are marked as small samples, such as Slaten's curveball whiff rate on nine swings. Stuff+ was not checked because it has no public pitch-level source. The written coaching notes were left as written. Both reports list these gaps in their data-check line. The one simulator test that used fixed usage numbers (F3-7) now moves usage relative to the stored mix, which keeps its intent. All 54 platform tests still pass.

## Whiff models

The shape model estimates each swing's chance of a whiff from velocity, spin, induced vertical break, horizontal break and batter side. For pitches other than fastballs it adds the gap from the pitcher's main fastball as it stood before that game. That is the season to date once he has thrown 25 of it, otherwise his most recent earlier season. There is one logistic regression per pitch group on standardized second-degree terms. It was fit on 2024 and 2025 swings and tested on 2026 swings, and it runs in the page. Intervals come from 1,000 resamples of 2026 pitchers (seed 33).

| Pitch group | Log loss, type average | Shape model | Gain, 2026 (95% interval) | Gain, pitchers held out | Calibration error | Slope |
| --- | ---: | ---: | --- | --- | ---: | ---: |
| Four-seamers and sinkers | 0.4819 | 0.4765 | 0.0054 (0.0041 to 0.0068) | 0.0039 (0.0000 to 0.0064) | 0.8 pts | 1.10 |
| Cutters, sliders and sweepers | 0.6047 | 0.5999 | 0.0048 (0.0033 to 0.0064) | 0.0040 (0.0025 to 0.0056) | 0.8 pts | 0.98 |
| Curveballs | 0.6218 | 0.6206 | 0.0012 (−0.0018 to 0.0044) | −0.0012 (−0.0052 to 0.0027) | 2.7 pts | 0.65 |
| Changeups and splitters | 0.6275 | 0.6221 | 0.0054 (0.0037 to 0.0075) | 0.0042 (0.0023 to 0.0063) | 0.8 pts | 0.86 |

The held-out test fits on four fifths of pitchers and scores the other fifth's 2026 swings, five times over. The shape model held up there for every group except curveballs, where it did no better than a pitch-type average and spread its predictions too far. The page warns about this wherever a curveball estimate appears.

A second model adds plate location from the batter's side, scaled to his strike zone, using boosted trees. Its AUC rises from 0.55–0.61 to 0.72–0.81, so location matters far more than shape for a single swing. It is less well calibrated on 2026, which fits with the plate-location and ABS changes that season.

At the level of each pitcher's pitch type (1,861 with 50+ swings in 2026), the average miss against the actual whiff rate was:

- 5.16 points for a pitch-type average
- 4.99 for the shape model
- 4.41 for shape and location

For next season, models fit on 2024 were applied to 2025 pitches and compared with 2026 whiff rates. The 2025 actual rate missed by 4.52 points, the shape estimate by 5.24 and the shape-and-location estimate by 4.49. The last two are too close to call without more testing. Shape is most useful where a pitch has little history, such as a new pitch, a small sample or a change in shape.

## What the lab found

These are starting points for video and conversations with the pitching staff, not conclusions.

- Scott's 2026 four-seamer drew whiffs on 28.0% of 446 scored swings. Its shape alone predicts 20.8%, and shape with location predicts 25.2%, so location explains much of the gap. His curveball missed on 14.8% of 61 swings against about 30% expected from either model.
- Scott releases his sweeper 2.4 inches from his four-seamer, his widest gap. His sweeper's movement sits 67 minutes off its spin direction, the largest gap in his arsenal. That is possible evidence of seam-shifted wake and worth checking further. His slider went from 139 pitches in 2024 to 1 in 2026 while his cutter went from 2 to 372. MLB.com describes the cutter as 1.5 mph harder than his former slider.
- Slaten's sweeper leaves his hand 4.3 inches from his four-seamer. His cutter drew whiffs on 18.6% of swings against 28.4% expected from shape, and location explains only part of that gap.
- Primary fastball velocity rose for all six rotation-to-relief pitchers, by 1.1 to 2.2 mph. Ashcraft's main fastball changed from a sinker to a cutter. Eli Morgan's four-seamer went from 90.4 to 92.1 mph and from 48.7% to 55.2% of his pitches, his slider whiff rate rose from 30.9% to 37.6%, and his FIP fell from 5.14 to 3.58.

## Files added or changed in 3.3.1

| File | Purpose |
| --- | --- |
| `import_savant.py` | Checks and stores the two Savant exports. |
| `data/arsenal/savant/` | The stored exports and `MANIFEST.json`. |
| `profile_audit.py` | Checks the stored profiles against the pitch data and, with `--apply`, writes the corrections and `src/profileAudit.ts`. |
| `data/arsenal/profile_values_3_2.json` | The stored values as they were in 3.2. |
| `data/arsenal/profile_audit.json` | Every checked value, its correction, basis and sample. |
| `data/arsenal/location_model_predictions.csv.gz` | Shape-and-location whiff estimates for the lab's pitches. |
| `data/arsenal/checks.json` | Reference checks, integrity, the Savant cross-check and games against Lahman. |
| `build_arsenal.py` | Builds the lab. It now reads the Savant exports and adds release measures, the stricter fastball features and the new model tests. |
| `src/arsenal.html`, `src/arsenal.js`, `src/arsenal.css` | The lab page, with the Release & spin view and the new model card. |
| `test_arsenal.py`, `test_browser.py`, `test_app.ts` | Data, model, audit, browser and report tests. |

The 3.3 files are unchanged in purpose: `pitches.csv.gz` (the public copy's pitches, now used for the cross-check), `league_pitcher_types.csv.gz`, `league.json`, `references.json`, `arsenal_summary.csv` and `NOTICE.txt`.

## Arsenal lab limits

- Eight pitchers is a small, hand-picked group. The league comparisons cover every pitcher, but findings about these eight do not generalize.
- Pitch names are Statcast's classifications. A reworked pitch can change names between seasons.
- Release figures and Morgan's 2021–22 seasons have no league comparison, because the league copy has no release fields and starts in 2024.
- Neither whiff model includes count, sequencing or deception, and neither can say what a change would do for one pitcher.
- The rotation-to-relief view shows what changed alongside the move. It cannot show what the move caused.

# 3.2 bullpen study

The 3.2 study asks how often FIP fell after a pitcher moved from a rotation-heavy season to a relief-heavy one. Open it from **Bullpen study** in the platform or as `public/bullpen-study.html`. Select a point in the chart or a name in the ledger to inspect a pitcher. **Print pitcher file** creates an individual case sheet. The CSV uses the current filters and search. The forecast section has a separate download for the complete test period.

## What changed in 3.2

The original 60 transitions included changes during a season and moves between levels. Every row showed a velocity increase. This release uses a separate set of consecutive MLB seasons and keeps decreases and small workloads visible. It cannot establish the dates, velocity changes or pitch-level effects of those transitions.

The source data cover 1970 through 2025. The outcome season always follows the qualifying season by one year. Team stints are combined by Lahman ID and calendar year. Each transition gets equal weight.

| Outcome after a qualifying season | Count |
| --- | ---: |
| No next-season MLB pitching record | 513 |
| Fewer than 80% relief appearances | 6,069 |
| At least 80% relief, fewer than 20 innings | 79 |
| At least 80% relief, 20 innings or more | 232 |
| **Total qualifying starter seasons** | **6,893** |

A qualifying starter season requires at least 10 starts, 50 innings and starts in 80% or more of appearances. The age of a pitcher, club, performance change and roster status do not affect this screen. Each appearance is a start or relief appearance according to G and GS. A pitcher with at least 80% relief appearances can still make some starts. No injury or transaction is inferred from an absence. Counts describe transitions. The 232 transitions represent 228 pitchers, four of whom appear twice.

## Results

| Screen | Transitions | FIP fell | Median change | Mean change |
| --- | ---: | ---: | ---: | ---: |
| Main, 20 or more IP | 232 | 137 | −0.250 | −0.254 |
| All workloads with recorded outs | 311 | 165 | −0.073 | +0.156 |
| At least 40 IP | 176 | 110 | −0.326 | −0.391 |
| All starts followed by all relief, 20 or more IP | 29 | 22 | −1.012 | −0.675 |
| Exclude transitions involving 2020 | 230 | 135 | −0.214 | −0.240 |

The mean changes sign when the 79 low-workload seasons enter the study. Brief outings can generate highly unstable rates, and an innings threshold may exclude a pitcher who struggled or was injured. The median is less sensitive. A team evaluating a switch should review both samples. These data do not estimate what the pitcher would have done if he had remained in the rotation.

### Example for a player development discussion

Eli Morgan started all 18 of his MLB appearances in 2021 and one of 50 in 2022. His FIP dropped from 5.14 to 3.58. Inspect the strikeout, walk and home run components, then compare Derek Holland’s 2018 and 2019 seasons. Before recommending a role, a scout or coach could check whether the pitcher’s secondary pitches held up against both sides of the plate. The season study does not contain those splits.

## Forecast design

The model asks a conditional question. Among pitchers who reached 20 innings in the new role, how close was a first-season forecast to the second season’s FIP? It does not predict assignment or durability. It does not validate the separate 3.1 workload simulator.

- Training consists of 171 transitions ending in 1971–2014. Test outcomes cover 61 transitions by 60 pitchers ending in 2015–2025. No pitcher appears in both groups. All coefficients and feature scales come from the training set.
- The ridge fit uses five inputs from the earlier season. They are FIP minus league ERA, strikeouts per 100 batters, walks plus hit batters per 100 batters, home runs per 100 batters and log batters faced. The target is next FIP minus the earlier league ERA. Features use population standard deviations, the intercept is free and the coefficient penalty is fixed at 25. Ordinary seasonal comparisons use the annual MLB FIP constant. No future workload or league constant enters the predictor.
- FIP equals (13 HR + 3 (BB + HBP) − 2 SO) divided by innings, plus the constant. All walks are included. Each constant sets aggregate league FIP equal to ERA using all AL and NL pitching records. No park or league split adjustment is made. All arithmetic uses outs and unrounded rates. The display uses baseball notation for innings.
- Ridge RMSE is 0.945, compared with 0.977 for a constant training average, 1.191 for the mean historical shift and 1.248 for carrying forward prior FIP. The ridge minus training-average difference is −0.032. The 95% percentile interval is −0.115 to +0.053 after 5,000 resamples of test pitchers with a fixed fit and seed 32025. This is a small, uncertain difference. Repeated pitcher seasons stay together. Era-level correlation and training variation are outside this interval.

## Data files

| File | Purpose |
| --- | --- |
| `data/eligibility.csv` | Every qualifying initial season with the following record if present. A and B mark the first and second season. Year is the second season. |
| `data/league.csv` | Combined AL and NL totals by season for league constants. |
| `data/transitions.csv` | All 232 main cases with component statistics. Only test rows have forecast fields. |
| `data/results.json` | Cohort totals, model coefficients, uncertainty and alternative screens. |
| `data/legacy_crosswalk.csv` | Maps the 60 original names to Lahman IDs. The final column checks annual role overlap within the supplied date window. An overlap does not authenticate the original pitch-level inputs. |
| `base/` | Unchanged 3.1 review files and exploratory data. The legacy verification script only checks the embedded 2026 snapshot. |
| `src/` | React component and editable HTML, JS and CSS for the new study. |

## Reproducing the 3.2 study

Building the study from the included data uses the standard library. The optional download requires network access and verifies the input hashes before rebuilding the cohort.

```sh
python build_study.py
python -m unittest test_study
# Optional full rebuild from pinned source tables
python build_study.py --download
# Optional independent check after downloading, requires NumPy
python verify_raw.py
```

# Credits

Minor league and MLB season totals for 3.4 come from the public [MLB Stats API](https://statsapi.mlb.com/api/v1/stats), collected Dec. 30, 2026. MLB data are provided by MLB Advanced Media. Rookie limits follow MLB's [Rookie Eligibility](https://www.mlb.com/glossary/rules/rookie-eligibility) glossary entry and FIP follows MLB's [FIP](https://www.mlb.com/glossary/advanced-stats/fielding-independent-pitching) entry. The 2021 structure is described in MLB's press release "[MLB Announces Minor League Baseball Teams](https://www.mlb.com/press-release/press-release-mlb-announces-new-modernized-player-development-system-and-the-120)," Feb. 12, 2021. The sample-size approach follows Jonah Pemstein, "[A Long-Needed Update on Reliability](https://blogs.fangraphs.com/a-long-needed-update-on-reliability)," FanGraphs, Sept. 19, 2016, and the [FanGraphs Library on sample size](https://library.fangraphs.com/principles/sample-size). Minor league translations follow the Major League Equivalencies Bill James popularized in his Baseball Abstract in the mid-1980s ([MLB.com, Feb. 15, 2022](https://www.mlb.com/news/negro-leagues-major-leagues-equivalencies)) and the test in Clay Davenport, "[DTs vs. MLEs: A Validation Study](https://www.baseballprospectus.com/news/article/49/dts-vs-mles-a-validation-study/)," Baseball Prospectus. Models are fit with [scikit-learn](https://scikit-learn.org/stable/modules/generated/sklearn.linear_model.LogisticRegression.html).

Pitch data come from [Baseball Savant](https://baseballsavant.mlb.com/). The lab's eight pitchers come from Savant's [Statcast Search](https://baseballsavant.mlb.com/statcast_search) exports, downloaded Dec. 30, 2026. League baselines come from Aidan Eichman's public copy, [aidaneichman/the-tell](https://github.com/aidaneichman/the-tell) (MIT License). Field definitions follow [Savant's CSV documentation](https://baseballsavant.mlb.com/csv-docs) and the MLB.com glossary entries for [pitch movement](https://www.mlb.com/glossary/statcast/pitch-movement) and [induced vertical break](https://www.mlb.com/glossary/statcast/induced-vertical-break).

Published figures come from these sources:

- Savant's 2026 pitcher pages for [Christian Scott](https://baseballsavant.mlb.com/player-scroll?player_id=681035) and [Justin Slaten](https://baseballsavant.mlb.com/player-scroll?player_id=686580)
- Theo DeRosa, "[How can Scott get even better for Mets?](https://www.mlb.com/mets/news/christian-scott-outlook-for-mets-in-2027)" MLB.com, Nov. 22, 2026
- Jared Greenspan, "[Scott's revamped pitch mix key to electric start to '26](https://www.mlb.com/mets/news/christian-scott-s-new-pitch-mix-key-to-early-2026-success)," MLB.com, May 11, 2026
- Robert Colonna, "[Christian Scott, Despite Length Issues, is Growing](https://metsmerizedonline.com/christian-scott-despite-length-issues-is-growing/)," Metsmerized Online, May 19, 2026

Season data come from the [SABR Lahman Baseball Database](https://sabr.org/lahman-database/), 2025 edition, via the [Lahman R package](https://cran.r-project.org/package=Lahman) and [Rdatasets by Vincent Arel-Bundock](https://github.com/vincentarelbundock/Rdatasets/tree/f91e6ed4824ad5cdb75c3a5495d228294d91a184/csv/Lahman). The source tables are Pitching and People. The included extracts aggregate team stints, join consecutive seasons and restrict the sample to qualifying pitchers. [FanGraphs' FIP overview](https://library.fangraphs.com/pitching/fip/) describes the formula and the ERA-scale constant.

Henrik Israelian is the creator and developer of the Player Development Platform, including the original architecture, research methodology, analytical framework, and subsequent enhancements through Version 3.5. AI-assisted development tools were utilized to support code implementation, refinement, and debugging across later versions, including the historical study, Arsenal Lab, and Prospect Lab. Research direction, methodological decisions, testing, documentation, and interpretation remain the responsibility of Henrik Israelian. The platform is an independent research project, and its models, assumptions, and findings should be independently evaluated before application in professional baseball operations.
