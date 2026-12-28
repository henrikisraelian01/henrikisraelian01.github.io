# Henrik Israelian · Baseball Operations Portfolio

My baseball operations portfolio. The featured projects are roster and transaction compliance, a Statcast data quality audit that now runs league-wide, and roster and payroll reports on all 30 clubs. It also has a full-season 2026 Statcast audit checked against Retrosheet, a reliever acquisition model, an arbitration comparables database, a payroll and CBT dashboard for all 30 clubs, six front-office decision memos, a Montreal expansion study, a 166-page paper on a salary floor and writing on the CBA.

**Tests** [![tests](https://github.com/henrikisraelian01/henrikisraelian01.github.io/actions/workflows/tests.yml/badge.svg)](https://github.com/henrikisraelian01/henrikisraelian01.github.io/actions/workflows/tests.yml) · every published number is pinned by a test. See [code/REPRODUCE.md](code/REPRODUCE.md).

**Live site:** https://henrikisraelian01.github.io

## What's here

| Path | What it holds |
|---|---|
| `index.html` | The main site. All styling and scripts are inside this one file. |
| `tools/` | Four interactive pages: the 2026 Statcast Audit, Reliever Targets for 2027, the Arbitration Comparables Database and the Payroll and CBT Dashboard. Each is one self-contained file. |
| `files/` | My résumé and the full PDFs of the Montreal expansion study and its Excel model. Also the 166-page salary floor paper, its executive summary, the 30 club reports and the six decision memos. The rest are the athlete immigration explainer, the mock arbitration brief, the CBA cheat sheet and four Clause & Effect articles. |
| `img/` | My photo and cover previews for the PDF cards. |
| `code/` | The Python and SQL behind the league-wide Statcast audit, the reliever model, the arbitration database, the payroll model, the Christian Scott audit, the Montreal study and the salary floor models. Each project has tests and a data dictionary. See `code/README.md` and `code/REPRODUCE.md`. |
| `.github/workflows/tests.yml` | Runs every test on GitHub each time the code changes. |

## Publishing on GitHub Pages

1. Create a new **public** repository named exactly `henrikisraelian01.github.io`.
2. Upload everything in this folder to the `main` branch and keep the folder structure.
3. Go to **Settings → Pages**. Under *Build and deployment*, choose **Deploy from a branch**. Then pick `main` and `/ (root)` and save.
4. The site goes live at https://henrikisraelian01.github.io within a few minutes.

If you use a different repository name, open `index.html` and replace every `henrikisraelian01/henrikisraelian01.github.io` with your `username/repository`. Those links power the "View on GitHub" buttons.

All work here is independent and uses public sources. It is not affiliated with MLB, the MLBPA or any club.
