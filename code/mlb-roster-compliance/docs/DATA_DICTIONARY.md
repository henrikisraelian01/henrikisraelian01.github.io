# Data dictionary

These are the columns on the Players sheet of both Excel workbooks and in `data/players.json`. The six required columns must pass before an upload loads. Optional columns that fail a check are kept as written and listed in the import report.

| Column | Required | Allowed values | Source and meaning |
|---|---|---|---|
| Club | yes | Three-letter code, e.g. NYM | The organization the player belongs to |
| Player | yes | Text | Player name as FanGraphs lists it |
| Pos | yes | e.g. SS, SP/RP, C/1B | FanGraphs position, with secondary positions after a slash |
| Bats/Throws | no | L, R or S | Bats for hitters and throws for pitchers (FanGraphs) |
| Age | no | Years with one decimal, e.g. 24.3 | FanGraphs age |
| Born | no | MM/DD/YYYY | MLB.com, 40-man players only |
| Level | yes | MLB, AAA, AA, A+, A, Rk, Inj, DFA | FanGraphs projected level. Inj means the injured list and DFA means designated for assignment |
| On 40-man | yes | Y or N | MLB.com 40-man page. This decides 40-man membership, not FanGraphs |
| Status | yes | ACTIVE, OPTIONED, INJURED, IL10, IL15, IL60, MILB, DFA | Built from the two columns above. A 40-man player at MLB is ACTIVE, on the injured list is INJURED and at any minor league level is OPTIONED. A designated player is DFA. Anyone else not on the 40-man is MILB |
| Options left | no | 0-4 or n/a | FanGraphs estimate. n/a means five or more years of service, so he cannot be optioned without consent |
| MLB service | no | Y.DDD, e.g. 3.102 | FanGraphs estimate of years and days. A season is 172 days, so DDD is always under 172 |
| Rule 5 (FanGraphs) | no | R5 or Dec'27 | R5 means he can be taken now if he is not on the 40-man. Dec'27 means he first becomes eligible in the December 2027 draft |
| Signed | no | 2024 or JUL 2015 | Draft year, or month and year for international and undrafted signings |
| Signing club | no | Club code | Club that first signed him |
| Draft round | no | Number | Blank for undrafted players |
| Draft pick | no | Number | Overall pick |
| How acquired | no | Text | FanGraphs, e.g. Trade (CLE) Jan'21 |
| Times optioned this season | no | 0-5 | Starts at 0. The transaction check adds to it when you option a player |
| Rule 5 pick | no | Y or N | Y for a player taken in the Major League phase who must stay on the active roster |
| Two-way player | no | Y or N | Y when MLB.com lists him under TWP. Two-way players do not count against the pitcher limit |
| Super Two 2027 | no | Y or N | From the arbitration database. Blank when it does not apply |
| Arbitration status | no | tendered, settled, non_tendered, extended, option | 2027 arbitration class status (MLB Trade Rumors) |
| Arbitration estimate ($M) | no | Number | Agreed salary if settled, otherwise the projection |
| Source | no | Text | Where the row came from. Uploaded rows record the file name |

## Clubs sheet

| Column | Meaning |
|---|---|
| Club, Name, League, Division | Club identity |
| Triple-A through Complex | Affiliate names for each level |
| 2027 tax payroll ($M) | FanGraphs RosterResource payroll breakdown, 2027 season, updated Dec. 27, 2026 |
| Tax payor status if over in 2027 | 1 for a first-time payor, 2 for a second straight year, 3 for third or more, under the expired agreement's rules |

## Rule cards sheet

One row per rule card: ID, rule, severity, the dates it applies, a plain-English explanation, exceptions and sources. The same cards drive the app.
