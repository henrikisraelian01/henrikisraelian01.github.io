# Reliever model and Mets target list

Which numbers from one season predict how a reliever pitches the next? This project tests seven answers on three seasons of Statcast and Retrosheet data. It then uses the best one to rank every reliever in the 2027 arbitration class as a trade target for the Mets, with the cost of each one under the tax.

The result is the decision memo on the site, *Trade for Justin Slaten, a reliever arbitration underprices* (`files/Mets_Acquisition_Memo_Justin_Slaten.pdf`), and the interactive list at [tools/bullpen-targets.html](https://henrikisraelian01.github.io/tools/bullpen-targets.html).

## What is here

| File | What it does |
|---|---|
| `features.py` | One row per pitcher-season from a Statcast file: strikeout, walk, whiff, chase, zone and ground-ball rates, wOBA and xwOBA allowed, fastball velocity and run value. Runs, innings and starts come from Retrosheet |
| `reliever_model.py` | Tests seven predictors. It chooses on 2024 to 2025, tests on 2025 to 2026 and refits the chosen model on both |
| `targets.py` | Projects every 2026 reliever for 2027, joins the arbitration class and its salary estimates, and prices each one for the Mets. Only relievers still on one-year terms count, so Mason Miller (six-year extension, Dec. 1) and the non-tendered relievers are out |
| `tests/` | 11 tests. They pin the samples, the out-of-sample results, the buy-low groups, the pool of relievers still on one-year terms, the Mets cost and every figure in the memo |
| `DATA_DICTIONARY.md` | Every column in the data and output files |

## The test

Relievers had to pitch at least 70% of their games in relief and face 100 batters in the first season, then face 80 or more the next. The target is wOBA allowed the next season, weighted by batters faced. wOBA is the run value of what batters did. It tracks runs closely but carries less luck than ERA.

| Predictor, 2025 to 2026 test (189 relievers) | wOBA error | Correlation with 2026 wOBA | with 2026 xwOBA | with 2026 ERA |
|---|---|---|---|---|
| League average | .0436 | | | |
| Same wOBA | .0436 | .13 | .17 | .10 |
| ERA | .0435 | .08 | .11 | .07 |
| FIP | .0446 | .06 | .16 | .06 |
| xwOBA | .0431 | .22 | .34 | .17 |
| K-BB% | .0428 | .25 | .37 | .18 |
| **Skills: K%, BB%, whiff%, GB%** | **.0426** | **.26** | **.37** | **.18** |

No single-season number predicts a reliever well. The skills model cuts the error by about 2% against the league average, while ERA does no better than guessing the average. What matters for a front office is the ranking, and there the skills model sorts relievers more than three times as well as ERA.

Two out-of-sample groups make the same point. Seven 2025 relievers had a top-quarter projection and an ERA of 4.00 or higher. As a group they went from a 4.68 ERA to 2.80 in 2026. Fourteen had an ERA under 3.00 with weak skills, and they went from 2.40 to 3.70.

## From projection to price

- Runs saved compare a reliever's projected wOBA with an average reliever's, over 250 batters (about 60 innings). Each point of wOBA is worth 0.641 runs per plate appearance, estimated from every pitcher with 300 or more batters faced in 2024 to 2026.
- The chance he beats an average reliever uses the model's error on the 2026 test, .0426 of wOBA.
- Salary is the blend from the [arbitration database](../arbitration). The Mets pay $2.10 for each added dollar in 2027 if the 2026 tax lines carry over, from the [payroll model](../payroll).
- Inside each service class, 2027 arbitration salaries rank-correlate .70 with saves, .47 with strikeout rate and .18 with the model's projection. That gap is the opening the memo uses.

## Run it

```
cd code
pip install -r requirements.txt
cd bullpen-targets
python reliever_model.py
python targets.py
python -m pytest tests
```

The three `data/features_*.csv` files ship with the code. To rebuild them and the pitch mix from the pitch data, download the Statcast copies and the Chadwick register first.

```
python ../statcast-league/fetch_snapshot.py --all-seasons
python ../get_data.py
python reliever_reliever_model.py --snapshot ../statcast-league/data/snapshot
python targets.py --snapshot ../statcast-league/data/snapshot
```

## Known limits

- Three seasons give two pairs of years, so the model is fit on 178 relievers and tested on 189. Small groups such as the seven buy-low relievers are a signal, not proof.
- The Statcast copy leaves out pitches with no pitch type. Strikeouts on automatic strikes are missing as a result, which costs 40 of 517 pitchers with 100 or more batters faced between one and four strikeouts. Retrosheet's counts are used wherever they exist.
- Trade cost in prospects, injuries and park effects are not modeled. The memo covers the injury question by hand.

I chose the predictors, the test design and the pricing rules and checked the results against the sources. I map out the logic in Python and SQL, and AI coding tools write most of the code.
