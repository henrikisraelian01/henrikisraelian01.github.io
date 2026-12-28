"""Which season-one numbers predict a reliever's next season? Choose on 2024 to 2025, test on 2025 to 2026.

    python reliever_model.py              # reads data/features_YYYY.csv, writes output/model_test.json and output/model.json
    python reliever_model.py --snapshot DIR   # rebuild the features from the Statcast copies in DIR first

The target is wOBA allowed the next season, weighted by plate appearances. wOBA is the run value of what
batters did, so it tracks runs closely but carries less luck than ERA. ERA the next season is reported too.
"""
import argparse, json
from pathlib import Path

import numpy as np
import pandas as pd
import statsmodels.api as sm

HERE = Path(__file__).resolve().parent
SEASONS = [2024, 2025, 2026]
MIN_PA, MIN_PA_NEXT = 100, 80          # plate appearances in the first season, and in the next one
RELIEF, RELIEF_NEXT = 0.7, 0.5          # share of games in relief, first season and next
MODELS = {                              # name -> predictors from the first season
    'League average': [],
    'Same wOBA': ['woba'],
    'ERA': ['era'],
    'FIP': ['fip'],
    'xwOBA': ['xwoba'],
    'K-BB%': ['kbb'],
    'Skills': ['k_pct', 'bb_pct', 'whiff_pct', 'gb_pct'],
}
CHOSEN = 'Skills'


def load_features(folder=HERE / 'data'):
    out = {}
    for y in SEASONS:
        f = pd.read_csv(Path(folder) / f'features_{y}.csv')
        lg_era = f.P_ER.sum() * 27 / f.P_OUT.sum()
        raw = (13 * f.P_HR.sum() + 3 * (f.P_BB.sum() + f.P_HP.sum()) - 2 * f.P_SO.sum()) / (f.P_OUT.sum() / 3)
        f['fip'] = (13 * f.P_HR + 3 * (f.P_BB + f.P_HP) - 2 * f.P_SO) / f.ip + (lg_era - raw)
        f['kbb'] = f.k_pct - f.bb_pct
        out[y] = f
    return out


def pairs(F, a, b):
    nxt = F[b][['pitcher', 'woba', 'xwoba', 'era', 'pa', 'ip', 'relief_share']].add_suffix('_next').rename(columns={'pitcher_next': 'pitcher'})
    m = F[a].merge(nxt, on='pitcher')
    keep = (m.relief_share >= RELIEF) & (m.pa >= MIN_PA) & (m.pa_next >= MIN_PA_NEXT) & (m.relief_share_next >= RELIEF_NEXT)
    return m[keep].dropna(subset=sum(MODELS.values(), [])).reset_index(drop=True)


def fit(df, cols, target='woba_next'):
    X = sm.add_constant(df[cols]) if cols else np.ones((len(df), 1))
    return sm.WLS(df[target], X, weights=df.pa).fit()


def predict(model, df, cols):
    X = sm.add_constant(df[cols], has_constant='add') if cols else np.ones((len(df), 1))
    return np.asarray(model.predict(X))


def wstats(pred, y, w):
    e = y - pred
    r = np.corrcoef(pred, y)[0, 1] if np.std(pred) > 0 else 0.0
    return dict(rmse=float(np.sqrt((w * e ** 2).sum() / w.sum())), mae=float((w * e.abs()).sum() / w.sum()), r=float(r))


def runs_per_woba(F):
    """Runs allowed per plate appearance for each point of wOBA, from pitchers with 300 or more plate appearances."""
    x = pd.concat([f[f.pa >= 300] for f in F.values()])
    m = sm.WLS(x.P_R / x.P_TBF, sm.add_constant(x.woba), weights=x.pa).fit()
    return float(m.params['woba']), float(m.rsquared), int(len(x))


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('--snapshot', help='folder with statcast_YYYY.csv.gz copies, to rebuild data/features_YYYY.csv')
    a = ap.parse_args(argv)
    if a.snapshot:
        import features
        reg = features.register()
        for y in SEASONS:
            features.season_table(Path(a.snapshot) / f'statcast_{y}.csv.gz', y, reg).to_csv(HERE / 'data' / f'features_{y}.csv', index=False)
    F = load_features()
    train, test = pairs(F, 2024, 2025), pairs(F, 2025, 2026)
    rows = []
    for name, cols in MODELS.items():
        m = fit(train, cols)
        p = predict(m, test, cols)
        w = test.pa_next
        s = wstats(p, test.woba_next, w)
        rows.append(dict(model=name, predictors=', '.join(cols) or 'none', woba_rmse=round(s['rmse'], 4), woba_mae=round(s['mae'], 4),
                         woba_r=round(s['r'], 3), xwoba_r=round(wstats(p, test.xwoba_next, w)['r'], 3),
                         era_r=round(wstats(p, test.era_next, test.ip_next)['r'], 3)))
    table = pd.DataFrame(rows)
    # out-of-sample checks on the chosen model, fit on 2024 to 2025 only
    m = fit(train, MODELS[CHOSEN])
    test = test.assign(proj=predict(m, test, MODELS[CHOSEN]))
    resid_sd = float(np.sqrt((test.pa_next * (test.woba_next - test.proj) ** 2).sum() / test.pa_next.sum()))
    q1, med = test.proj.quantile(0.25), test.proj.median()
    groups = {'Top-quarter skills, ERA 4.00 or higher': test[(test.proj <= q1) & (test.era >= 4.0)],
              'Bottom-half skills, ERA under 3.00': test[(test.proj > med) & (test.era < 3.0)],
              'Every reliever in the test': test}
    buy_low = [dict(group=k, pitchers=len(g), era_2025=round(float(np.average(g.era, weights=g.ip)), 2),
                    era_2026=round(float(np.average(g.era_next, weights=g.ip_next)), 2),
                    woba_2026=round(float(np.average(g.woba_next, weights=g.pa_next)), 3), ip_2026=round(float(g.ip_next.sum()), 1))
               for k, g in groups.items()]
    final = fit(pd.concat([train, test]), MODELS[CHOSEN])            # the chosen model, refit on both pairs of seasons
    rpw, r2, n = runs_per_woba(F)
    out = dict(train=dict(seasons='2024 to 2025', pitchers=len(train)), test=dict(seasons='2025 to 2026', pitchers=len(test)),
               rules=dict(min_pa=MIN_PA, min_pa_next=MIN_PA_NEXT, relief_share=RELIEF, relief_share_next=RELIEF_NEXT),
               results=table.to_dict('records'), chosen=CHOSEN,
               coefficients={k: round(float(v), 5) for k, v in final.params.items()},
               runs_per_pa_per_woba=round(rpw, 4), runs_fit=dict(r2=round(r2, 3), pitcher_seasons=n),
               residual_sd=round(resid_sd, 4), buy_low_test=buy_low)
    (HERE / 'output').mkdir(exist_ok=True)
    json.dump(out, open(HERE / 'output' / 'model_test.json', 'w'), indent=1)
    table.to_csv(HERE / 'output' / 'model_test.csv', index=False)
    print(table.to_string(index=False))
    print(json.dumps({k: out[k] for k in ['train', 'test', 'coefficients', 'runs_per_pa_per_woba']}, indent=1))
    return out


if __name__ == '__main__':
    main()
