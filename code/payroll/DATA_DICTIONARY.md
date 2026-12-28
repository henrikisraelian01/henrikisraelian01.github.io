# Data dictionary: payroll and CBT model

Money is in US$ millions. Each raw file's first lines name its source, the page address and the date FanGraphs last updated the page.

## data/raw/ (fields split by `|`)

| File | Fields | What it holds |
|---|---|---|
| `fangraphs_breakdown_2027.txt` | club code, 2027 payroll, 2027 tax payroll, guaranteed %, arbitration %, pre-arbitration %, 2028 committed, 2029 committed, 2030 committed | FanGraphs RosterResource 2027 Payroll Breakdown for all 30 clubs, updated Dec. 27, 2026. Committed salary is guaranteed cash |
| `fangraphs_clubs.txt` | section, club, player, AAV, 2027, 2028, 2029, 2030, 2031 | Contract detail from the team payroll pages of the Mets, Yankees, Phillies, Blue Jays and Red Sox. Section `G` is a guaranteed contract. Section `T` holds the club's totals, with `payroll` (cash) and `cbt` (tax payroll) rows. In a year column, `FA` means he is a free agent, `opt:X` an option worth X and a blank no salary |
| `cbt_2026_payors.txt` | club, paid 2024, paid 2025, paid 2026, status if over in 2027 | Which clubs paid the tax in each year. Status 1 is a first-time payor, 2 a second straight year and 3 three or more |

## cbt.py

| Name | Meaning |
|---|---|
| `THRESHOLDS` | Base tax lines from 2022 to 2026, in dollars |
| `TIER_STARTS` | Where each surcharge tier starts above the base: 0, $20M, $40M and $60M |
| `RATES` | Rate in each tier for status 1, 2 and 3 |
| `tax(payroll, threshold, status)` | The bill, in dollars |
| `tiers(threshold)` | The four tier lines for a base threshold |
| `next_status(status, paid)` | Next year's status. A year under the line resets a club to first-time rates |

## output/clubs_2027.csv (30 rows) and the `clubs` list in payroll_model.json

| Column | Meaning |
|---|---|
| `code`, `club` | FanGraphs club code and name |
| `payroll_2027`, `cbt_2027` | Projected 2027 cash payroll and tax payroll |
| `guaranteed_pct`, `arb_pct`, `prearb_pct` | Share of 2027 payroll from guaranteed contracts, arbitration estimates and pre-arbitration players |
| `commit_2028`, `commit_2029`, `commit_2030` | Guaranteed cash already committed |
| `paid_2026`, `status_2027` | Whether the club paid in 2026, and its rate status if it pays in 2027 |
| `tax_2027_freeze`, `tax_2027_trend` | 2027 tax under each scenario |
| `room_2027_freeze`, `room_2027_trend` | Base line minus tax payroll. Negative means over |
| `cost_per_dollar_2027_freeze`, `cost_per_dollar_2027_trend` | One plus the marginal rate. What a club pays per dollar of salary it adds |
| `cap_room_2028_committed` | $258.2M minus 2028 committed cash. Negative means already over |
| `floor_gap_2028_committed` | How far 2028 committed cash sits below $180.2M, or 0 |

## output/payroll_model.json

| Key | What it holds |
|---|---|
| `clubs` | The 30 rows above |
| `detail` | For each of the five clubs, its `contracts`, its `payroll` and `cbt` totals by year, its `status_2027` and its `scenarios` |
| `detail.*.scenarios` | For `freeze`, `trend` and `mlb_proposal`, one entry per year from 2027 to 2031 with the `line`, the amount `over` it, the `tax` and the `status`. Under `mlb_proposal` the 2028 and later lines are the cap, and `tax` is empty because a cap is a limit, not a tax |
| `totals` | League tax and payor counts for 2027, the clubs over the 2028 cap on committed cash, and the number below the floor |
| `cap`, `floor`, `lines_2026` | $258.2M, $180.2M and the 2026 tier lines |
