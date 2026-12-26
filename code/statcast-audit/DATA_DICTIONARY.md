# Data dictionary: Christian Scott Statcast audit

The input is a Baseball Savant pitch-level export in Savant's own column names (see `../statcast-league/DATA_DICTIONARY.md` for the columns the checks read). Every output keeps all 2,753 rows. Nothing is deleted.

## Columns added in the clean file (1_dq_checks.py)

| Column | Meaning |
|---|---|
| `hb`, `ivb` | Arm-side horizontal break and induced vertical break, inches |
| `is_pitch` | False for the two pitch clock rows with no tracking |
| `dq_pitch_metrics_ok` | Safe to use in pitch averages |
| `dq_spin_missing` | Tracked, but no spin |
| `dq_tag_review` | Placeholder in the first pass. Script 2 records each tag decision in `dq_note` (see the weak spots in the code lessons) |

## Columns added in the reconciled file (2_reconcile.py)

| Column | Meaning |
|---|---|
| `pitch_type_original` | The tag exactly as Savant published it |
| `pitch_type` | The tag after review. Four pitches changed |
| `dq_note` | Why each pitch was retagged or kept, in plain English |
| `dq_spin_ok` | Usable spin. False for the May 1, 2026 outage and the blanked May 30 readings |
| `dq_movement_low_confidence` | True for the May 1, 2026 start at Angel Stadium |
| `dq_bbe` | A ball in play with a batted-ball type |
| `dq_bunt` | A bunt. Savant leaves bunts out of average exit velocity, which is check DQ-17 |

## Outputs (in output/)

| File | What it holds |
|---|---|
| `issue_log.csv` | DQ-01 to DQ-16 with what was found, what it affects, the action and a status. DQ-17 is checked in `2_reconcile.py` |
| `dq_results.json` | Every number the audit card quotes |
| `scott_statcast_clean.csv` | First-pass file with flags |
| `scott_statcast_reconciled.csv` | Final file with retags, notes and flags |
| `scott_statcast.sqlite` | The clean file loaded into SQLite by `3_sql_checks.py` |
| `movement_points.csv` | Points for the movement chart |
| `breakout.json` | The 2027 breakout case: 2026 totals, each pitch type, month by month and workload scenarios |
