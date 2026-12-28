# Data dictionary: reliever model and Mets target list

Rates are shares between 0 and 1 unless noted. Money is in US$ millions. `pitcher` is the MLBAM ID and `retro_id` the Retrosheet ID.

## data/features_YYYY.csv (2024, 2025, 2026)

One row per pitcher-season, built by `features.py` from the Statcast copy and Retrosheet's season lines.

| Column | Meaning |
|---|---|
| `pitcher`, `player_name`, `throws`, `retro_id`, `season` | Who and when |
| `pitches`, `pa`, `bip` | Pitches, plate appearances with a result, and batted balls with tracking, in the Statcast copy |
| `swing_pct`, `whiff_pct`, `zone_pct`, `chase_pct`, `first_strike_pct` | Swings per pitch, misses per swing, pitches in the strike zone (zones 1 to 9), swings at pitches outside it, and strikes on 0-0 |
| `k_pct`, `bb_pct`, `hr_pct` | Strikeouts, unintentional walks and home runs per plate appearance |
| `woba`, `xwoba` | wOBA allowed, and expected wOBA from exit velocity and launch angle on batted balls |
| `xwoba_con`, `hard_hit_pct`, `gb_pct`, `babip` | Expected wOBA on contact, batted balls at 95 mph or more, batted balls under 10 degrees, and hits per ball in play other than home runs |
| `fb_type`, `fb_velo`, `fb_ivb`, `fb_share` | His most-thrown fastball (FF or SI), its average speed and induced vertical break in inches, and its share of his pitches |
| `run_value_per_100` | Statcast's change in run expectancy per 100 pitches, from the batting side. Negative is good for the pitcher |
| `P_G`, `P_GS`, `P_OUT`, `P_TBF`, `P_R`, `P_ER`, `P_SO`, `P_BB`, `P_HR`, `P_HP`, `P_SV`, `P_HLD` | Retrosheet's games, starts, outs, batters faced, runs, earned runs, strikeouts, walks, home runs, hit batters, saves and holds |
| `ip`, `era`, `ra9`, `relief_share` | Innings, ERA, runs per nine and share of games in relief, from those lines |

## data/pitch_mix_2026.csv

One row per candidate pitcher and pitch type in 2026: `pitches`, `velo`, `whiff_pct`, `run_value_per_100` and `usage`.

## output/model_test.json and model_test.csv

| Key | Meaning |
|---|---|
| `train`, `test` | Season pairs and how many relievers each holds |
| `rules` | The playing-time and role rules for the sample |
| `results` | For each predictor: wOBA error (`woba_rmse`, `woba_mae`, weighted by next-season batters faced) and its correlation with next-season wOBA, xwOBA and ERA |
| `coefficients` | The chosen model, refit on both pairs. Projected wOBA = const + the sum of each coefficient times its rate |
| `residual_sd` | The chosen model's error on the 2026 test, used for the chance a reliever beats average |
| `runs_per_pa_per_woba` | Runs per plate appearance for each point of wOBA |
| `buy_low_test` | The two out-of-sample groups in the README, with their ERA before and after |

## output/targets_2027.csv (61 rows)

Every 2027 arbitration-eligible reliever with 100 or more batters faced in 2026 who is still on one-year terms (status `tendered` or `settled` in the arbitration database as of Dec. 27, 2026) and is not on the Mets. Extensions, non-tenders and 40-man removals are left out.

| Column | Meaning |
|---|---|
| `player`, `team`, `status`, `service` | From the arbitration database. `team` is his club on Dec. 27, 2026 |
| `pa`, `ip`, `era`, `fip`, `P_SV`, `P_HLD`, rates | His 2026 season, as above |
| `proj_woba` | 2027 projection from the chosen model |
| `runs_saved` | Runs saved over 250 batters against an average reliever's projection |
| `p_better_than_average` | Chance his 2027 wOBA beats an average reliever's, from the model's test error |
| `era_runs_saved`, `gap_runs` | What his 2026 ERA would say over the same 250 batters, and how far the model differs from it |
| `mlbtr_projection`, `comp_estimate`, `salary_2027` | MLB Trade Rumors' projection, the comparable-player estimate and their blend, which is used as the salary |
| `mets_cost`, `runs_per_10m` | Salary times $2.10, and runs saved per $10 million of that cost |
| `rank_value` | Rank by runs saved |

## output/targets_summary.json

The Mets' cost per added dollar and the 2027 tax figures behind it, the average reliever's projection, the rank correlations between salary and each 2026 number, and the eight best values among the top quarter by runs saved.
