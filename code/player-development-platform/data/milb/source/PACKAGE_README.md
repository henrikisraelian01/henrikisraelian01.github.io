# MiLB and MLB season leaderboards, 2006–2026

Prepared for Henrik Israelian's Player Development Platform v3.4.
Snapshot fetched December 30, 2026. Source: MLB's publicly reachable Stats API, not FanGraphs.

## Data and coverage

| File | Rows | Unique player IDs | Columns |
| --- | ---: | ---: | ---: |
| MLB_hitting_2006-2026.csv | 22,681 | 5,332 | 42 |
| MLB_pitching_2006-2026.csv | 15,782 | 3,884 | 58 |
| MiLB_hitting_2006-2026.csv | 119,854 | 27,349 | 42 |
| MiLB_pitching_2006-2026.csv | 125,848 | 28,131 | 58 |

Total: **284,165** season-level stat rows across **270** verified API responses. Minor league unique player IDs: **46,126**. MLB unique player IDs: **6,213**. The files share **6,110** player IDs. Of those, **4,830** have a first observed MLB season strictly later than their first observed minor league season; this is a linkage diagnostic only, not an authenticated prospect/promotion count.

Coverage diagnostics across both levels and groups: 5 missing age, 2 missing name, 1 invalid player ID, 8,700 reported Mexican League, 0 missing reported team, 15,786 multi-team aggregate rows, 0 missing PA/BF, 9,672 zero PA/BF, 0 innings-versus-outs discrepancies. Empty queries: 0.

The CSVs include regular-season records, including unqualified players reported by the API. Scope is MLB (sport ID 1), Triple-A (11), Double-A (12), High-A / historical Class A Advanced (13), Single-A / historical Class A (14), historical Short-season A (15, through 2019), and Rookie (16). The canceled 2020 minor league season is intentionally omitted; MLB 2020 remains. The source historically classified the Mexican League (league ID 125) as AAA, so its reported aggregates are also retained. Exclude the Mexican League and verify mixed-team rows if building a strictly MLB-affiliated development cohort. No other sport IDs, postseason, spring training or exhibitions were queried. Level names are normalized for convenience; the source's classification abbreviation is preserved. The 2021 realignment should be considered in historical comparisons.

## Files and schema

- `MiLB_hitting_2006-2026.csv` and `MiLB_pitching_2006-2026.csv`: one row per player, season and minor league level, separately for batting and pitching.
- `MLB_hitting_2006-2026.csv` and `MLB_pitching_2006-2026.csv`: MLB regular-season outcomes for linkage and evaluation.
- `source_manifest.csv`: exact source URL, expected/returned row count, raw JSON SHA-256, query scope and original raw response filename for every request.
- `coverage.csv`: query-level counts, missing ages/names, invalid IDs, reported Mexican League rows, missing teams, multi-team indicators, missing/zero PA or BF and IP-versus-outs discrepancies.
- `validation_summary.json`: aggregate row counts and ID linkage diagnostics.
- `v3_3_1_spot_check.csv`: 108 of 108 MLB statistical values match the corrected platform’s Lahman-derived starter-to-reliever study (six pitchers, two seasons apiece, nine counting statistics per season). This tests selected overlaps, not the whole dataset. `compare_existing.py` reproduces the cross-check with the corrected v3.3.1 ZIP supplied as a command-line argument.
- `collect.py`, `assemble.py`: reproducible retrieval and normalization scripts. Separate raw JSON responses aren't distributed; hashes document the snapshot and permit checking independently retrieved bytes. The live API may revise historical data, so refreshed hashes can differ.

All CSVs are UTF-8 with BOM. `player_id` is the MLBAM player identifier and is the cross-season join key. `player_name` is the reported full name. `season`, `sport_id`, `level` and `game_type` give the source scope. `reported_team_id/name`, `reported_league_id/name`, `numTeams` and `position` are the API's metadata on the aggregate row. One 2006 Rookie pitching record has a source player ID of 0 (unidentified); it is retained for source row reconciliation, excluded from unique player totals, and must not be used as a join key or prospect record. Missing names are also retained and reported. Age is the source-reported age; the precise age reference date is not established here. Other columns retain MLB API statistic field names; values are not replaced with estimates. Blank cells reflect missing source fields. Source rate placeholders (if any) are retained. Use `outs` for innings arithmetic: in baseball notation, 4.1 means 4 innings and 1 out, not 4.1 decimal innings. 

Batting includes fields such as gamesPlayed, plateAppearances, atBats, hits, extra-base hits, walks, strikeouts, avg, obp, slg, ops, rbi and stolen bases. Pitching includes gamesPitched, gamesStarted, inningsPitched, outs, battersFaced, earnedRuns, hits, walks, strikeouts, era, whip, saves, holds and additional counting statistics where returned. Look at the CSV headers and coverage before modeling. The source data are season aggregates rather than event-level or game-level records.

## Source and replication

API endpoint: https://statsapi.mlb.com/api/v1/stats

Sports classifications: https://statsapi.mlb.com/api/v1/sports

Example public query (2024 Double-A hitting):
https://statsapi.mlb.com/api/v1/stats?stats=season&group=hitting&sportIds=12&season=2024&gameType=R&playerPool=ALL&limit=5000

Exact field-restricted requests used for the extract are in source_manifest.csv. Each query requests a maximum of 5,000 rows; validation requires the returned count to equal totalSplits, so a truncated result cannot silently pass. Every record is checked for the requested season, level, stat group, and uniqueness of its player ID within that query. The normalization checks the raw hashes, expected scope and row counts again, verifies unique player-season-level-group keys, and reads back each CSV to verify its row count. This is an internal source-integrity audit, not independent verification of every statistic against a second provider.

To refresh, extract the package into a directory, create `raw/`, and run `python collect.py` followed by `python assemble.py` (Python 3 and curl required; no paid credentials). Writes are placed in `export/`. The downloader skips validated cached raw files; remove them first for a fresh snapshot. It saves a manifest and will reject incomplete/unexpected query results. The assembly script refuses to proceed when any query failed.

## Use in the promotion readiness project

- Use the season/level/player ID keys, never a fuzzy name match. Exclude player ID 0; review missing names, Mexican League aggregates and mixed-team records before modeling affiliated prospects. Treat hitting and pitching outcomes separately (including possible two-way players).
- Define the prediction snapshot and outcome window before fitting. A season-level next-year higher-level appearance is an observable proxy for advancement; a same-year MLB or upper-level appearance cannot establish the order of assignments.
- These rows do not distinguish prospects from MLB veterans on rehab or optioned assignments and do not provide exact promotion dates, transactions, time in organization, full player-team stint histories or scouting grades. Track those with separate sources if needed. A multi-team row may represent several stints; the single reported team is not an organizational history.
- The earliest MLB season in this extract is the first one observed within the window, not necessarily a career debut. Exclude left-censored MLB veterans and known rehab appearances when building prospect cohorts; exclude right-censored seasons from evaluation if their outcome window has not yet elapsed.
- Use PA and BF or outs minimums, age relative to level, K/BB rates and league-year context; don't treat small samples as equally reliable. Build and evaluate on chronological splits to avoid leakage. Use the same cutoff for feature availability and future MLB outcomes. The extract includes 2026 data; these cohorts cannot have a full later-year outcome as of the snapshot date.
- This is a baseline public statistical source. No FanGraphs wRC+, WAR, FIP, park factors, advanced plate discipline, projection/scouting grades, or Statcast pitch-level measurements were acquired. If those inputs are needed, add independently documented data and join on verified IDs. Do not label a derived metric as the official FanGraphs version.
