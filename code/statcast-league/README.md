# League-wide Statcast audit

The checks from my Christian Scott audit, rebuilt to run on every pitcher in a season at once. The single-pitcher audit asked whether one file could be trusted. This version asks the same question about a full season of Statcast data. Then it ranks parks, games and pitchers by how much of their data needs a second look.

**Status.** The pipeline has now run on the full 2026 regular season: 714,114 pitches from 868 pitchers in 2,429 games, in about 14 seconds. On Christian Scott's 2,753 pitches it still gives the same answers as the hand-built audit, check by check. The full-season run adds a second, independent source. Every Statcast plate appearance is lined up with Retrosheet's play-by-play, so each check's findings can be confirmed or explained.

## The 2026 full-season run

```
python fetch_snapshot.py        # the public 2026 copy of Savant's export and MLB's schedule, checked by SHA-256
python ../get_data.py           # the Chadwick register
python run_full_season.py       # writes output/2026_full/
```

**The data.** Baseball Savant cannot be reached from every environment, so the run uses a public copy of Savant's 2026 regular-season export. It was pulled from Savant's CSV endpoint on Sept. 30, 2026 and committed with SHA-256 checksums to [aidaneichman/the-tell](https://github.com/aidaneichman/the-tell). `fetch_snapshot.py` pins one commit and checks every byte. The copy keeps 40 of Savant's 118 columns and leaves out rows with no pitch type. `snapshot.py` adds the club and park for each game from MLB's 2026 schedule and records which checks the copy supports.

| Check | Coverage on the copy |
|---|---|
| Duplicates, spin coverage, implausible spin, pitch tags, outing shifts, innings, totals vs official lines | Full |
| Missing tracking, schema drift, value ranges, pitch sequence, player IDs | Part. The Retrosheet cross-check fills in the missing rows |
| Field agreement | Not run. `api_break_x_arm` is not in the copy |

**What Retrosheet confirms.** `retro_xcheck.py` matches each game through MLB's schedule, then lines up the plate appearances inside it by batter, in order.

- All 2,429 games match, and every final score agrees.
- All 183,786 Statcast plate appearances line up with Retrosheet. The pitcher agrees on every one.
- The batter agrees on all but 22. In each of those, a pinch hitter took over during the plate appearance. Retrosheet's substitution records confirm all 22. Statcast lists the batter who started, and Retrosheet lists the one charged with the result.
- The pitch count agrees on 183,754 plate appearances (99.98%).
- The result agrees on 183,415. Another 301 have no result row in the copy, because the result came on a row with no pitch, such as an automatic ball. The last 70 are scoring differences that need a look.
- Retrosheet has 547 plate appearances the copy does not. 418 are automatic intentional walks and 39 ended before a pitch, so no Statcast row is expected. The other 90, with 349 pitches in 15 games, are **tracking gaps**: stretches where Retrosheet records pitches and the Statcast copy has none.
- The 350 plate appearances that check LQ-08 flags for skipped pitch numbers are all explained. 330 skip an automatic ball or strike, and 20 are missing a pitch from the copy.

**Season totals.** Against Retrosheet's season lines, 524 of 868 pitcher-seasons match on innings, starts, strikeouts and walks as they stand. After adding back the rows the copy is missing, 847 match. Walks and strikeouts after a mid-plate-appearance pitching change go to the responsible pitcher (Rules 9.15 and 9.16), and outs a reliever makes on a pickoff before his first pitch go to him. Of the other 21, 15 pitched in a tracking gap and 6 are off by one or two outs and need a look at the play-by-play.

The counting rule for innings changed along the way. In a file with whole games, the outs for a plate appearance now come from the next plate appearance in the game, whoever pitched it. That fixed 179 pitcher-seasons whose last batter of an outing ended on a runner out. Single-pitcher files, like Scott's, still use the pitcher's own next plate appearance, and the Scott tests still pass.

## Run it on Savant's full export

The easy way is the notebook. Open `statcast_league_audit.ipynb` in [Google Colab](https://colab.research.google.com) and run the cells in order. It downloads the season, runs the audit, shows the results and zips the outputs.

From a terminal:

```
pip install -r ../requirements.txt -r requirements-fetch.txt
python fetch_season.py --season 2026
git clone --depth 1 https://github.com/chadwickbureau/register ../register
python run_audit.py --input "data/statcast_2026/*.csv.gz" --register ../register/data --out output/2026
python -m pytest tests
```

Add `--official official_2026.csv` to check season totals against official lines, and `--write-clean` to save every pitch with its flags.

## What it checks

| ID | Check | What it looks for | What happens to the data |
|---|---|---|---|
| LQ-01 | Duplicate pitches | Two rows with the same game, plate appearance and pitch number | Every copy is flagged |
| LQ-02 | Missing tracking | Rows with no speed, spin or movement, usually pitch clock calls | Kept for ball-strike counts, left out of pitch metrics |
| LQ-03 | Spin coverage | Tracked pitches with no spin, rolled up by outing, game and park | Flagged. Whole-game outages are listed by park |
| LQ-04 | Schema drift | Columns that are empty in every row | Listed so nobody joins on them |
| LQ-05 | Implausible spin | Spin under 500 rpm on anything but a knuckleball | Blanked, with the original kept in `release_spin_rate_raw` |
| LQ-06 | Value ranges | Speed, spin, extension, movement, location and arm angle outside physical limits | Flagged |
| LQ-07 | Field agreement | The two horizontal break fields disagreeing once the sign is flipped for the pitcher's hand | Flagged, with agreement reported by hand |
| LQ-08 | Pitch sequence | A plate appearance that skips a pitch number, or a count past 3 balls or 2 strikes | Flagged |
| LQ-09 | Pitch tags vs movement | A pitch much closer to another of the pitcher's pitch types than to its own tag | Flagged with the type it looks like. The tag stays as published |
| LQ-10 | Outing-level shifts | An outing whose primary fastball moved 2 inches or 1.5 mph from the pitcher's season average | Each flag gets a verdict (below) |
| LQ-11 | Innings count logic | Innings rebuilt from the game state against a count of plate appearance results | Innings come from the game state |
| LQ-12 | Totals vs official lines | Innings, starts, strikeouts and walks against an official file, when one is given | Mismatches are routed |
| LQ-13 | Player IDs | Pitcher, batter and fielder IDs against the Chadwick register, plus pitchers who share a name | Joins use the MLBAM ID only |

LQ-12 runs only when `--official` is given, and LQ-13 only when `--register` is given. Without them the IDs shift up by one or two.

Every threshold lives in `config.py`, with the reason for it beside each number.

## How an outing shift gets its verdict

The rules run in this order, and the first one that fits wins.

1. **The game was at Coors Field.** The verdict is "Legitimate," because thin air changes movement for every pitcher.
2. **The park recorded no spin for any of his pitches that day.** The verdict is "Likely capture issue."
3. **Most pitchers in the same game moved the same way.** The verdict is "Likely park calibration." The single-pitcher audit could not make this call, since it only saw one pitcher.
4. **At least 75 percent of his other pitch types moved with the fastball.** The verdict is "Likely tracking calibration."
5. **Anything else.** The verdict is "Needs video," and only these outings go to a person.

Rule 4 is stricter than the rule in the first Scott script. That script blamed the tracking on July 8, 2024 at PNC Park because his other pitches moved an inch on average. My review found that only his arm-side pitches changed, so it was the pitcher. A calibration error moves every pitch, so the league rule now asks for most of his pitch types to move before it blames the tracking. On Scott's file it now reaches the same verdict I reached by hand.

## How innings are counted

Counting outs from each plate appearance's result misses outs made on the bases, such as caught stealing and pickoffs. The pipeline counts outs from the game state instead.

In a file that holds whole games, the next plate appearance is the next one in the game, whoever pitched it.

1. **The next plate appearance is in the same half-inning.** The outs are the change in `outs_when_up`.
2. **It's in a new half-inning.** The half ended at 3 outs.
3. **It's the last plate appearance of the game.** A top half always ended at 3 outs. A bottom half did too, unless the home team won on the play. Then the outs are those made during it plus the outs on its result.

In a file that holds one pitcher's outings, the same rules use his own next plate appearance, and his last one of a game counts the outs made during it plus the outs on its result.

Starters are the pitchers who threw their team's first pitch of the game. A reliever who enters in the first inning is not counted as a starter.

## What it gives you

| File | One row per |
|---|---|
| `issue_log.csv` | Check |
| `pitcher_report.csv` | Pitcher-season, with every check's count, sorted by how much needs attention |
| `park_report.csv` | Park, with spin outages, park-wide shift games and flagged outings |
| `game_spin_coverage.csv` | Game |
| `outing_monitor.csv` | Pitcher outing, with the fastball shift and its verdict |
| `park_wide_shift_games.csv` | Game where most pitchers moved the same way |
| `tag_flags.csv` | Pitch flagged for tag review |
| `rare_tags.csv` | Pitch type thrown 4 or fewer times in a season |
| `implausible_spin.csv` | Pitch with an impossible spin reading |
| `innings_game_state.csv` | Pitcher-season, with innings from the game state and from results |
| `official_comparison.csv` | Pitcher-season, when official lines are given |
| `namesake_pitchers.csv` | Pitcher who shares a name with another register entry |
| `summary.json` | Run, with row counts and every check's result |

The full-season run adds these, all in `output/2026_full/`.

| File | One row per |
|---|---|
| `coverage.csv` | Check, with how much of it the 40-column copy supports |
| `shift_verdicts.csv` | Verdict, with the number of flagged outings |
| `official_comparison.csv` | Pitcher-season, against Retrosheet's lines before and after adding back missing rows |
| `sequence_gaps_explained.csv` | Plate appearance that skips a pitch number, with Retrosheet's explanation |
| `xcheck_games.csv` | Game, with its Retrosheet ID, both final scores and how its plate appearances agree |
| `xcheck_batter_changes.csv` | Plate appearance where the two sources name different batters |
| `xcheck_result_differences.csv` | Plate appearance where the results differ |
| `xcheck_pitch_count_differences.csv` | Plate appearance where the pitch counts differ |
| `xcheck_retrosheet_only.csv` | Retrosheet plate appearance with no Statcast row, and why |

`data/retrosheet_2026_pa.csv.gz`, `data/retrosheet_2026_games.csv` and `data/retrosheet_2026_prepitch_outs.csv` are Retrosheet's 2026 plate appearances, games and pre-pitch outs, built by `retro_xcheck.build_retrosheet_tables`. They ship with the code, so the cross-check runs without the Chadwick tools. `DATA_DICTIONARY.md` defines every column.

## Tests

`tests/test_audit_lib.py` builds small tables where the right answer is known, then checks each rule against them. Examples:

- **Missing outs.** A game where a runner is caught stealing, so the results alone show 2 outs and the game state shows 3.
- **Mislabeled pitch.** A slider tagged as a four-seamer.
- **Park-wide shift.** A game where four pitchers' fastballs all move 3 inches.

`tests/test_full_season.py` tests the cross-check on small cases (pitch codes, batter changes, doubleheader IDs, outs after a pickoff) and pins every published 2026 figure. With the Statcast copy downloaded, it reruns the whole season and requires the same results.

`tests/test_reproduces_scott.py` runs the pipeline on Scott's real file and requires the same answers as the hand-built audit. Those answers include:

- the May 1, 2026 spin outage
- the 66, 70 and 351 rpm readings
- the three tag flags
- the outing verdicts
- 110.0 innings, 23 starts, 134 strikeouts and 47 walks

The suite passes on pandas 3.0.5 and on pandas 2.2.3, so it runs whichever version Colab has installed.

## Known limits

- **Parks come from the schedule when it is given.** Savant has no park column. The full-season run takes each park from MLB's schedule, so the Mexico City, Field of Dreams and Williamsport games count for those parks. Without a schedule, games carry the home club's code.
- **The tag check only judges each pitcher against himself.** It catches a pitch that doesn't look like the rest of his pitches of that type. It can't catch a whole pitch type that was labeled wrong all season.
- **Official scoring can split a plate appearance.** It can charge a walk to the pitcher who left mid-count. The full-season run moves those to the responsible pitcher using Retrosheet. Other runs show them as mismatches in LQ-12.
- **The 2026 copy is not Savant's full export.** It has 40 columns and no rows without a pitch type. The coverage table says which checks that limits, and the notebook runs every check on the full export.
- **Spin under 500 rpm is exempt only for knuckleballs.** A position player's lob can trip LQ-06 on speed, which is why the speed floor is 30 mph here instead of the 60 mph used for Scott.

I designed the checks, set the thresholds and verified the results against my hand-built audit and Retrosheet. I map out the logic in Python and SQL, and AI coding tools write most of the code.
