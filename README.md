# Henrik Israelian · Baseball Operations Portfolio

I work in business immigration and conduct independent baseball operations research. My featured projects cover player development, transaction compliance and Statcast data quality. The [portfolio](https://henrikisraelian01.github.io/) also includes 30 club reports, six decision memos, a Montreal expansion study, salary floor research and writing on the CBA.

## Player Development Platform 3.5

[Open the platform](https://henrikisraelian01.github.io/tools/player-development.html) · [Prospect lab](https://henrikisraelian01.github.io/tools/prospect-lab.html) · [Pitch arsenal](https://henrikisraelian01.github.io/tools/arsenal-lab.html) · [Bullpen study](https://henrikisraelian01.github.io/tools/bullpen-study.html) · [Code, methods and tests](code/player-development-platform/)

The prospect lab covers 7,883 players in 30 farm systems, with 7,891 profiles because eight players have both hitting and pitching records. The 2026 snapshot supports planning for 2027. Depth charts reflect season totals. The next-season participation model counts recorded MLB and affiliated minor league games before performance filters. A gap alone cannot establish roster status. See the [participation audit](code/player-development-platform/data/prospects/participation_audit.json).

### Four decisions

| Case | Decision | Explore |
|---|---|---|
| [Cleveland](reports/player-development/case-study-guardians-promotion-readiness.pdf) | Where should Ryan Cesarini open 2027? | [Plan](https://henrikisraelian01.github.io/tools/prospect-lab.html#plan-825761) |
| [Milwaukee](reports/player-development/case-study-brewers-breakout-candidate.pdf) | Does Brock Wilken merit a second scouting look? | [Profile](https://henrikisraelian01.github.io/tools/prospect-lab.html#player-694385) |
| [New York Mets](reports/player-development/case-study-mets-middle-infield-depth.pdf) | How should the club allocate middle infield playing time? | [Depth chart](https://henrikisraelian01.github.io/tools/prospect-lab.html#depth-NYM) |
| [Cincinnati](reports/player-development/case-study-reds-pitcher-regression-risk.pdf) | What should the staff check after Graham Ashcraft’s walk spike? | [Pitch trends](https://henrikisraelian01.github.io/tools/arsenal-lab.html#ashcraft-2026/trends) |

**Tests** [![tests](https://github.com/henrikisraelian01/henrikisraelian01.github.io/actions/workflows/tests.yml/badge.svg)](https://github.com/henrikisraelian01/henrikisraelian01.github.io/actions/workflows/tests.yml) · See [reproduction instructions](code/REPRODUCE.md) for the separate platform, compliance and research test suites.

**Live site:** https://henrikisraelian01.github.io

## What's here

| Path | What it holds |
|---|---|
| `index.html` | The main site. All styling and scripts are inside this one file. |
| `tools/` | Player development and its three standalone modules, roster compliance, the Statcast audit, reliever targets, arbitration and payroll. |
| `files/` | My résumé and the full PDFs of the Montreal expansion study and its Excel model. Also the 166-page salary floor paper, its executive summary, the 30 club reports and the six decision memos. The rest are the athlete immigration explainer, the mock arbitration brief, the CBA cheat sheet and four Clause & Effect articles. |
| `img/` | My photo and cover previews for the PDF cards. |
| `code/` | Source, tests and data for the platform, roster compliance and seven research projects. See [the code index](code/README.md). |
| `.github/workflows/tests.yml` | Automates the original research checks. The platform has its own test commands. |

## Publishing on GitHub Pages

1. Create a new **public** repository named exactly `henrikisraelian01.github.io`.
2. Upload everything in this folder to the `main` branch and keep the folder structure.
3. Go to **Settings → Pages**. Under *Build and deployment*, choose **Deploy from a branch**. Then pick `main` and `/ (root)` and save.
4. The site goes live at https://henrikisraelian01.github.io within a few minutes.

If you use a different repository name, open `index.html` and replace every `henrikisraelian01/henrikisraelian01.github.io` with your `username/repository`. Those links power the "View on GitHub" buttons.

All work here is independent and uses public sources. It is not affiliated with MLB, the MLBPA or any club.
