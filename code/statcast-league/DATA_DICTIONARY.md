# Data dictionary: league-wide Statcast audit

Units follow Statcast unless noted. Speeds are in mph, spin in rpm, movement in inches and positions in feet. `pitcher` is the MLBAM ID. `game_year` is the season.

## Input

A Baseball Savant pitch-level export, one row per pitch, in Savant's own column names. The audit reads these columns:

| Column | Meaning |
|---|---|
| `game_pk`, `at_bat_number`, `pitch_number` | Game ID, plate appearance number within the game and pitch number within the plate appearance. Together they identify one pitch |
| `game_date`, `game_year`, `game_type` | Date, season and game type (R is regular season) |
| `home_team`, `away_team`, `inning`, `inning_topbot` | Teams and the half-inning |
| `pitcher`, `player_name`, `p_throws`, `batter`, `fielder_2` to `fielder_9` | Player IDs, the pitcher's name and throwing hand |
| `pitch_type`, `description`, `events` | Pitch tag, pitch result and plate appearance result |
| `balls`, `strikes`, `outs_when_up` | Count and outs before the pitch |
| `release_speed`, `release_spin_rate`, `release_extension`, `release_pos_z`, `arm_angle` | Release measurements |
| `api_break_x_arm`, `pfx_x`, `pfx_z` | Horizontal break toward the arm side, horizontal movement from the catcher's view and vertical movement, all in feet |
| `plate_x`, `plate_z` | Location at the plate |

## Columns the audit adds to every pitch

| Column | Meaning |
|---|---|
| `hb` | Arm-side horizontal break in inches (`api_break_x_arm` × 12, or `pfx_x` with the sign set by hand when that field is missing) |
| `ivb` | Induced vertical break in inches (`pfx_z` × 12) |
| `is_pitch` | True when the row has tracking. False rows are pitch clock calls and similar |
| `venue` | Park. The schedule's park name in the full-season run, otherwise the home team code |
| `dq_duplicate` | Shares a game, plate appearance and pitch number with another row |
| `dq_untracked` | No speed, spin or movement |
| `dq_spin_missing` | Tracked, but no spin |
| `dq_spin_outage_outing` | Part of an outing where every tracked pitch lost spin |
| `release_spin_rate_raw` | Spin exactly as Savant published it |
| `dq_spin_implausible` | Spin under 500 rpm on a pitch that isn't a knuckleball. `release_spin_rate` is blank on these rows |
| `dq_out_of_range` | A tracking value outside the limits in `config.py` |
| `dq_field_gap` | The two horizontal break fields disagree after the sign flip |
| `dq_sequence` | Belongs to a plate appearance that skips a pitch number |
| `dq_tag_review` | Much closer to another of the pitcher's pitch types than to its own tag |
| `dq_tag_looks_like` | The pitch type it sits closest to, when `dq_tag_review` is True |

## Output tables

### pitcher_report.csv

| Column | Meaning |
|---|---|
| `pitcher`, `game_year`, `player_name` | Pitcher-season |
| `rows`, `tracked`, `untracked` | All rows, rows with tracking and rows without |
| `no_spin`, `no_spin_pct` | Tracked pitches with no spin, as a count and a percent of tracked |
| `implausible_spin`, `out_of_range` | Rows flagged by LQ-05 and LQ-06 |
| `tag_flags`, `tag_flag_pct` | Pitches flagged by LQ-09, as a count and a percent of tracked |
| `outings`, `shift_outings`, `needs_video` | Outings with a primary fastball, outings flagged by LQ-10 and flagged outings no rule could explain |
| `gs`, `ip`, `ip_naive`, `outs_missed_by_events` | Starts and innings from the game state, innings from results alone, and the outs that results alone miss |
| `k`, `bb` | Strikeouts and walks |
| `namesake_risk` | Shares a name with another register entry |
| `attention` | Sort key. Tag flags plus implausible spin plus 5 for each outing that needs video |

### park_report.csv

| Column | Meaning |
|---|---|
| `venue` | Home team code |
| `games`, `outage_games` | Games played there and games where every tracked pitch lost spin |
| `tracked`, `no_spin`, `no_spin_pct` | Tracked pitches and those with no spin |
| `park_wide_shift_games` | Games where most pitchers' fastballs moved the same way |
| `shift_outings` | Outings flagged by LQ-10 there |

### outing_monitor.csv

| Column | Meaning |
|---|---|
| `pitcher`, `player_name`, `game_year`, `game_pk`, `game_date`, `venue` | Outing |
| `fastball`, `n` | Primary fastball (FF or SI, whichever he threw more that season) and how many he threw in the outing |
| `hb`, `ivb`, `velo`, `relz`, `arm` | Outing averages for that fastball: horizontal break, vertical break, speed, release height and arm angle |
| `d_hb`, `d_ivb`, `d_velo`, `d_relz`, `d_arm` | Outing average minus season average |
| `other_types_hb`, `other_types_n` | Average horizontal-break change of his other pitch types in the outing, and how many types had 3 or more pitches |
| `axis` | Whichever of `hb` and `ivb` moved more |
| `other_types_moved_share` | Share of his other pitch types that moved at least 1 inch the same way as the fastball on that axis |
| `flag` | Moved at least 2 inches or 1.5 mph, on 5 or more fastballs |
| `park_wide_shift` | Most pitchers in the same game moved the same way |
| `note` | The verdict, from the rules in the README |

### Other tables

| File | Columns |
|---|---|
| `issue_log.csv` | `id`, `check`, `found`, `affects`, `action`, `rows` (rows or items involved), `status` (Passed, Resolved, Routed, Reviewed) |
| `game_spin_coverage.csv` | `game_pk`, `game_date`, `venue`, `tracked`, `no_spin`, `share` (no-spin share), `outage` |
| `park_wide_shift_games.csv` | `game_pk`, `game_date`, `venue`, `pitchers` (outings in that game) |
| `tag_flags.csv` | Pitch ID columns, `pitch_type` (published tag), `dq_tag_looks_like`, `release_speed`, `hb`, `ivb`, `inning` |
| `rare_tags.csv` | `pitcher`, `game_year`, `pitch_type`, `n` |
| `implausible_spin.csv` | Pitch ID columns, `pitch_type`, `release_speed`, `release_spin_rate` as published |
| `innings_game_state.csv` | `pitcher`, `game_year`, `games`, `outs`, `outs_naive`, `pa`, `gs`, `k`, `bb`, `ip`, `ip_naive`, `outs_missed_by_events` |
| `official_comparison.csv` | The innings table plus `IP`, `GS`, `SO`, `BB` from the official file, `outs_official` and `matched` |
| `namesake_pitchers.csv` | `pitcher`, `name`, `register_entries_with_name` |
| `summary.json` | Row, pitcher and game counts, run time and every check's result |

## Full-season run: columns added by snapshot.py

| Column | Meaning |
|---|---|
| `home_team`, `away_team` | Savant club codes, from MLB's schedule through `game_pk` |
| `venue_name` | The park the game was played in, from the schedule |
| `game_year`, `game_type` | Season from `game_date`, and R. The copy holds regular-season games only |

## Retrosheet tables (data/retrosheet_2026_*)

| File and column | Meaning |
|---|---|
| `retrosheet_2026_pa.csv.gz` | One row per Retrosheet event that ends a plate appearance, including ones cut short when the inning ended |
| `GAME_ID`, `EVENT_ID` | Retrosheet game ID (home club, date, game number) and event number |
| `INN_CT`, `BAT_HOME_ID` | Inning, and 1 when the home team bats |
| `BAT_ID`, `PIT_ID`, `RESP_PIT_ID` | Batter, pitcher on the mound and the pitcher charged with the batter |
| `EVENT_CD` | Retrosheet event code (2 out, 3 strikeout, 14 walk, 15 intentional walk, 20 to 23 single to home run, and so on) |
| `pitches`, `auto_balls`, `auto_strikes` | Pitches thrown, and pitch clock calls with no pitch (codes V and A) |
| `truncated`, `replaced_batter` | Plate appearance cut short, and the batter a pinch hitter replaced during it |
| `retrosheet_2026_games.csv` | One row per game: ID, date, game number, clubs, park, innings and final score |
| `retrosheet_2026_prepitch_outs.csv` | Outs a pitcher made on the bases before his first pitch, with the pitcher before him (`prev_pit`) |

## Full-season outputs

| File and column | Meaning |
|---|---|
| `coverage.csv`: `coverage`, `note` | Full, Part or Not run on the 40-column copy, and why |
| `official_comparison.csv`: `k`, `bb`, `outs`, `gs` | Statcast's counts |
| `SO`, `BB`, `outs_official`, `GS` | Retrosheet's season line |
| `k_adj`, `bb_adj`, `outs_adj` | Statcast's counts after adding back missing rows and moving plays to the responsible pitcher |
| `all_match_after`, `note` | Everything matches after that step, or the reason it does not |
| `sequence_gaps_explained.csv`: `explained_by` | Automatic ball or strike, pitch missing from the copy, or not aligned |
| `xcheck_*.csv`: `batter_agrees`, `result_note`, `batter_note`, `why` | How each disagreement is explained |
| `xcheck_games.csv`: `score_agrees`, `statcast_only_pa`, `retro_only_pa` | Final scores agree, and plate appearances only one source has |
