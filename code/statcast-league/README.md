# League-wide Statcast audit

The checks from my Christian Scott audit, rebuilt to run on every pitcher in a season at once. The single-pitcher audit asked whether one file could be trusted. This version asks the same question about a full season of Statcast data. Then it ranks parks, games and pitchers by how much of their data needs a second look.

**Status.** The pipeline is built and tested. On Scott's 2,753 pitches it gives the same answers as the hand-built audit, check by check. On a synthetic season the size of a real one (646,287 pitches, 820 pitchers, 2,430 games) it runs in about 5 seconds and peaks under 1 GB of memory. The first full-season run, on 2026, is next. The notebook below downloads the season from Baseball Savant and runs it in Google Colab.

## Run it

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

1. **The pitcher's next plate appearance is in the same inning.** The outs are the change in `outs_when_up`.
2. **It's in a new inning.** The inning ended at 3 outs.
3. **It's his last plate appearance of the game.** The outs are those made during it plus the outs on its result.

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

`DATA_DICTIONARY.md` defines every column.

## Tests

`tests/test_audit_lib.py` builds small tables where the right answer is known, then checks each rule against them. Examples:

- **Missing outs.** A game where a runner is caught stealing, so the results alone show 2 outs and the game state shows 3.
- **Mislabeled pitch.** A slider tagged as a four-seamer.
- **Park-wide shift.** A game where four pitchers' fastballs all move 3 inches.

`tests/test_reproduces_scott.py` runs the pipeline on Scott's real file and requires the same answers as the hand-built audit. Those answers include:

- the May 1, 2026 spin outage
- the 66, 70 and 351 rpm readings
- the three tag flags
- the outing verdicts
- 110.0 innings, 23 starts, 134 strikeouts and 47 walks

The suite passes on pandas 3.0.5 and on pandas 2.2.3, so it runs whichever version Colab has installed.

## Known limits

- **Parks come from the home team code.** Savant has no park column, so games at neutral sites carry the home club's code.
- **The tag check only judges each pitcher against himself.** It catches a pitch that doesn't look like the rest of his pitches of that type. It can't catch a whole pitch type that was labeled wrong all season.
- **Official scoring can split a plate appearance.** It can charge a walk to the pitcher who left mid-count. Those cases show up as mismatches in LQ-12 and need a person.
- **Spin under 500 rpm is exempt only for knuckleballs.** A position player's lob can trip LQ-06 on speed, which is why the speed floor is 30 mph here instead of the 60 mph used for Scott.

I designed the checks, set the thresholds and verified the results against my hand-built audit. I used AI coding tools to write the scripts.
