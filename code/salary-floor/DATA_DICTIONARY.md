# Data dictionary: salary floor models

## Inputs downloaded by get_data.py

From [markroepke/payroll_per_win](https://github.com/markroepke/payroll_per_win/tree/main/data).

| File | Columns |
|---|---|
| `payrolls_opening_day.csv` | `season`, `team`, `opening_day_payroll_usd`, `source`, `notes`. One row per club-season, 26 seasons |
| `wins_by_season.csv` | `season`, `team`, `wins`, `losses`, `games`, `prorated_wins`, `runs_scored`, `runs_allowed` |
| `playoff_teams.csv` | `season`, `team` |

The payroll and wins model uses 2006 to 2025 without 2020, which gives 570 team-seasons. Relative payroll is a club's opening-day payroll divided by that season's average. Wins are scaled to 162 games.

## Inputs in the repository

| File | Columns |
|---|---|
| `data/championship_cohorts.csv` | One row per title team in MLB, the NBA, the NFL and the NHL, 1995 to 2025 (123 rows). `baseline_n` is the title team's roster count. Then, for `h1`, `h2`, `h3` and `h5` years later: `_retained_n` (still on the roster), `_rate` (share retained), `_weighted_rate` (share weighted by games) and `_status` |
| `data/club_inputs_2026.csv` | `club`, `payroll` (2026 luxury-tax payroll estimate, US$ millions), `revenue` (2025 revenue, US$ millions) |

## data/mlb_evidence.sqlite (19 tables)

The paper's evidence database, built from the sources cited in the paper and its supplement. The `prior_` tables come from my earlier contract research database.

| Table | Rows | What it holds |
|---|---|---|
| `championship_cohorts` | 123 | The title-team roster file above |
| `retention_summary` | 40 | Retention by league, window and horizon, with bootstrap intervals |
| `ownership_register` | 30 | Each club's operating entity and reported principal owners, with source IDs |
| `ownership_events` | 10 | Disclosed ownership stakes and changes |
| `original_bibliography_audit` | 242 | Every citation in the paper, with its review status |
| `source_checks` | 13 | Checks of cited sources, with the verified URL and what was checked |
| `current_contract_terms_sample` | 53 | Large current contracts, with the arithmetic check of reported AAV |
| `historical_payroll_summary` | 14 | Payroll records by year, 2011 to 2024 |
| `new_sources` | 24 | Additional sources, with title, URL and scope |
| `supplemental_source_page_register` | 17 | Source lines extracted from supplement pages |
| `all_url_occurrences` | 446 | Every URL printed in the paper, by page |
| `prior_recent_reported_contracts` | 64 | Recently reported contracts |
| `prior_selected_annual_contract_schedules` | 36 | Year-by-year salaries for selected contracts, 2027 to 2031 |
| `prior_deferred_contracts` | 48 | Contracts with deferred money |
| `prior_salary_distribution` | 2 | Salary bands by year |
| `prior_salary_2026_club_summary` | 30 | 2026 salary bands by club |
| `prior_2027_estimated_club_payroll` | 30 | 2027 payroll and luxury-tax payroll estimates by club |
| `prior_reconciliation_flags` | 7 | Places where two sources disagreed and how each was settled |
| `prior_sources` | 18 | Sources for the `prior_` tables |

## Outputs (in output/)

| File | What it holds |
|---|---|
| `repro.json` | Regression results (`pooled`: 10.09 wins per unit of log relative payroll, 95 percent interval 6.47 to 13.71, about 7.0 wins from doubling payroll), payroll groups, retention and the financing model |
| `payroll_wins_points.csv` | The 570 team-seasons behind the scatter on the site |
| `retention_repro.csv` | Title-team retention with 10,000 bootstrap resamples |
