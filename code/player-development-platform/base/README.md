# MLB Player Development Platform, v3.1 review copy

This is a portfolio prototype built from the supplied Markdown. The original upload and website are unchanged. The React component embeds its data and runs offline once compiled. It requires a React TSX project, lucide-react and Tailwind CSS. Render the default export in that project. GitHub Pages needs the built site. A TSX file alone will not load as a web page.

## Reproduce the checks

Use Python 3.10 or later with NumPy. SQLite is built into Python. DuckDB is optional. In this directory, run

```sh
python sync_savant_registry.py --verify
python check_cohort.py
```

The first command checks the four bundled profiles, verifies pitcher FIP from event counts, recalculates the supplied 60-row benchmark and writes a new JSON snapshot. The second evaluates the ridge penalty inside each training fold. Neither command downloads live data or changes the React component. The React data and JSON are separate snapshots. An update to either requires checking the other.

## Changes in this copy

- Repaired three split newline strings in the generated Markdown export code. In the original Python template use a double backslash in the source to emit the single backslash needed by TypeScript.
- Used integer strikeouts, walks, hit batters, homers and outs for observed pitcher FIP. The project retains its 3.102 constant. For Slaten the supplied counts give (13 × 4 + 3 × 8 − 2 × 39) ÷ (94 ÷ 3) + 3.102 = 3.03817. The test still requires 3.04.
- Aligned Slaten’s pitch-count baseline and corresponding expected value with 508 pitches in 36 appearances, or 14.1 per outing. Updated his fielding line to .750 in four chances. Rebuilt the checksum and bundled JSON.
- Added checks for mismatched IDs, sample counts, pitching events, invalid rates and invalid individual shares. Report labels describe internal snapshot checks. The checksum covers selected fields. It does not authenticate the data source.
- Included an offline verifier. The draft live importer copied unrefreshed fields from a fixed 2026 record, so it was excluded from this copy. The original Markdown retains it.
- Kept the supplied cohort and workload model. The independent analysis is in check_cohort.py. The display still uses the original single-level cross-validation for model selection.

## What the scores mean

The supplied 60 pitchers all gained velocity and 59 had a lower calculated relief FIP. The sample mixes major and minor league transitions across several eras. These observations raise concern about how the sample was selected. No independent reconstruction of all historical inputs was performed.

| FIP model | Original leave-one-out RMSE | Outer test RMSE |
| --- | ---: | ---: |
| Unchanged | 1.8126 | 1.81258 |
| Mean historical shift | 0.8872 | 0.88716 |
| Ordinary least squares | 0.5962 | 0.59625 |
| Ridge | 0.5948 | 0.59654 |

The last column keeps the test pitcher out of penalty selection. Ridge and ordinary least squares are effectively tied. The model uses observed role workloads in the historical comparison. Performance on future transitions and coverage of the displayed ranges remain untested. The code checks for relative model rankings are specific to this sample.

## Source checks and limits

The 2026 pitch counts, strikeout rates, walk rates and average exit velocities were spot-checked against Baseball Savant. Review the season filters and individual events before relying on the separate bunt and competitive-contact counts. Other data, historical comparisons, roster status, developmental cues and target values remain supplied inputs or assumptions. No club endorsement is implied.

- [Christian Scott](https://baseballsavant.mlb.com/savant-player/christian-scott-681035)
- [Justin Slaten](https://baseballsavant.mlb.com/savant-player/justin-slaten-686580)
- [Chase DeLauter](https://baseballsavant.mlb.com/savant-player/chase-delauter-800050)
- [Travis Bazzana](https://baseballsavant.mlb.com/savant-player/travis-bazzana-683953)

The review covered TSX transpilation, the 54 in-app checks, mocked component and export paths, Python with SQLite and the nested benchmark. Browser rendering, printing, a full TypeScript type check and live data ingestion have not been verified.
