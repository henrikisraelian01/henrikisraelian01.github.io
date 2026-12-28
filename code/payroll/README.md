# Payroll and CBT model

Tax payroll and committed salary for all 30 clubs from 2027 to 2030, plus contract detail through 2031 for the Mets, Yankees, Phillies, Blue Jays and Red Sox. The Competitive Balance Tax is worked out under the rules that expired Dec. 1, 2026. MLB's proposed cap and floor are set against 2028.

The interactive version is on the site at [tools/payroll.html](https://henrikisraelian01.github.io/tools/payroll.html).

## What is here

| File | What it does |
|---|---|
| `cbt.py` | The tax calculator. Thresholds, rates, surcharge tiers and repeat-payor status from the 2022-26 Basic Agreement |
| `model.py` | Reads the three files in `data/raw/` and writes the 30-club table and the five-club detail under each scenario |
| `tests/` | 17 tests. The calculator reproduces the Dodgers' 2025 bill to the dollar, and the model reproduces every figure on the dashboard and in the memos |
| `DATA_DICTIONARY.md` | Every input field and output column |

## Scenarios

No agreement covers 2027 yet, so the thresholds are scenarios.

| Scenario | 2027 | 2028 and later |
|---|---|---|
| `freeze` | The 2026 lines stay in place ($244 million base, then $264M, $284M and $304M) | Same lines |
| `trend` | The base rises $3.5 million a year, its average from 2022 to 2026 | Keeps rising |
| `mlb_proposal` | The tax applies at 2026 levels | MLB's proposed $258.2 million cap and $180.2 million floor, held flat because MLB has not said how they would grow |

## Results

- Eight clubs would pay $501.8 million in 2027 tax if the 2026 lines hold, or $477.1 million if the base keeps rising. The record for 2026 was $502.9 million from nine clubs.
- The Dodgers are the only club whose 2028 guaranteed salary already tops the proposed cap, by $14.8 million.
- 25 clubs have less than the proposed $180.2 million floor committed for 2028, before arbitration, renewals and new signings.

| Club | 2027 tax payroll | 2027 tax, lines held flat | Cost of $1 added | 2028 tax payroll so far | Room under the 2028 cap |
|---|---|---|---|---|---|
| Mets | $384.1M | $129.5M | $2.10 | $248.5M | $9.7M |
| Yankees | $336.4M | $77.0M | $2.10 | $217.4M | $40.8M |
| Phillies | $322.1M | $61.3M | $2.10 | $188.1M | $70.1M |
| Blue Jays | $290.1M | $28.2M | $1.95 | $225.3M | $32.9M |
| Red Sox | $260.6M | $8.3M | $1.50 | $133.2M | $125.0M |

The five-club figures come from each club's own FanGraphs page, which carries one decimal place. The 30-club table uses FanGraphs' league breakdown, which rounds to the nearest million, so a club's 2027 tax can differ by up to $0.4 million between the two.

The two also measure 2028 differently. The 30-club table counts guaranteed cash salary. The five-club detail uses FanGraphs' 2028 tax payroll, which counts each contract at its average annual value and adds player benefits. MLB's proposed cap and floor would be measured on tax payroll, so the five-club room is the better guide. For the Mets it is $9.7 million on tax payroll against $32.2 million on cash.

## Run it

```
cd code
pip install -r requirements.txt
cd payroll
python model.py
python -m pytest tests
```

## Known limits

- Commitments for 2028 to 2030 are guaranteed contracts only. Every club's real payroll in those years will be higher once arbitration, renewals and signings are added.
- The tax is charged on the final tax payroll at season's end. These are December projections.
- A club's 2027 rate assumes the expired repeat-payor rules carry over. A new agreement could reset them.

I set the scenarios and the tax rules and checked the results against the sources. I map out the logic in Python and SQL, and AI coding tools write most of the code.
