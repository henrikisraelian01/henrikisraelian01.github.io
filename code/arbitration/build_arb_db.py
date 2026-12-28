"""Build the salary arbitration database.

Inputs
- data/raw/tracker_YYYY.txt   every case in MLB Trade Rumors' arbitration tracker, 2023 to 2026
- data/raw/filings.txt        every player who exchanged figures, with the figures and the result
- data/raw/projections_2027.txt  the 2027 class with service time and MLBTR's projection (Oct. 2, 2026)
- data/raw/class_moves_2027.txt  what has happened to each of those players since then: one-year deals,
  extensions, club options, non-tenders, removals and trades, with a source for each (class_moves_sources.txt)
- data/seasons/stats_YYYY.csv  season lines built by build_season_stats.py from Retrosheet
- Retrosheet roster files, to match each name in the trackers to a Retrosheet player ID

Output: data/arbitration.sqlite and CSV copies in data/
"""
import glob
import os
import re
import sqlite3
import sys
import unicodedata

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, 'data')
RAW = os.path.join(DATA, 'raw')
RETRO = os.environ.get('RETROSHEET', os.path.join(DATA, 'retrosheet'))

TEAM = {'Angels': 'ANA', 'Astros': 'HOU', 'Athletics': 'ATH', 'Blue Jays': 'TOR', 'Braves': 'ATL',
        'Brewers': 'MIL', 'Cardinals': 'SLN', 'Cubs': 'CHN', 'Diamondbacks': 'ARI', 'Dodgers': 'LAN',
        'Giants': 'SFN', 'Guardians': 'CLE', 'Marlins': 'MIA', 'Mariners': 'SEA', 'Mets': 'NYN',
        'Nationals': 'WAS', 'Orioles': 'BAL', 'Padres': 'SDN', 'Phillies': 'PHI', 'Pirates': 'PIT',
        'Rangers': 'TEX', 'Rays': 'TBA', 'Red Sox': 'BOS', 'Reds': 'CIN', 'Rockies': 'COL', 'Royals': 'KCA',
        'Tigers': 'DET', 'Twins': 'MIN', 'White Sox': 'CHA', 'Yankees': 'NYA'}
TRACKER_URL = {
    2023: 'https://mlbtraderumors.com/2023/01/2023-mlb-arbitration-tracker.html',
    2024: 'https://www.mlbtraderumors.com/2024/01/2024-arbitration-tracker.html',
    2025: 'https://www.mlbtraderumors.com/2025/01/2025-arbitration-tracker.html',
    2026: 'https://www.mlbtraderumors.com/2026/01/2026-arbitration-tracker.html',
}
FILING_URL = {
    'brewcrewball': 'https://www.brewcrewball.com/milwaukee-brewers-news/76917/a-recap-of-post-arbitration-deadline-contracts',
    'spotrac': 'https://spotrac.com/news/_/id/2624/2025-mlb-arbitration-review-2624',
    'ap2025': 'https://www.foxsports.com/articles/mlb/nathaniel-lowe-loses-to-washington-nationals-in-final-salary-arbitration-case-of-the-year',
    'ap2024': 'https://www.tsn.ca/mlb/tanner-scott-beats-miami-marlins-in-last-salary-arbitration-case-as-players-finish-9-6-1.2077684',
    'ap_ohearn': 'https://www.cbsnews.com/baltimore/news/ryan-ohearn-and-baltimore-orioles-agree-to-3-5-million-deal-and-avoid-arbitration/',
    'ap_coulombe': 'https://africa.espn.com/mlb/story/_/id/39416431/orioles-lhp-danny-coulombe-agree-one-year-23m-deal',
    'ap_perez': 'https://africa.espn.com/mlb/story/_/id/39363650/left-hander-cionel-perez-orioles-avoid-arbitration',
    'mlb_mize': 'https://www.mlb.com/news/casey-mize-tigers-agree-to-1-year-deal-avoid-arbitration',
    'mlb_garcia': 'https://www.mlb.com/news/adolis-garcia-signs-two-year-deal-with-rangers',
    'mlb_edman': 'https://www.mlb.com/news/tommy-edman-cardinals-agree-to-2-year-deal',
    'mlb_india': 'https://www.mlb.com/news/jonathan-india-reds-avoid-arbitration-with-two-year-deal',
    'mlbtr2023': 'https://www.mlbtraderumors.com/2023/01/requested-salary-figures-for-33-players-who-didnt-reach-agreements-by-arbitration-filing-deadline.html',
}
PROJ_URL = 'https://www.yardbarker.com/mlb/articles/projected_arbitration_salaries_for_2027/s1_13237_44379750'


def norm(name):
    s = unicodedata.normalize('NFKD', str(name)).encode('ascii', 'ignore').decode()
    s = s.lower().replace('.', '').replace("'", '').replace('-', ' ')
    s = re.sub(r'\b(jr|sr|ii|iii|iv)\b', '', s)
    return re.sub(r'\s+', ' ', s).strip()


def money(text):
    """'$5.2MM' -> 5.2, '$975K' -> 0.975 (US$ millions). None if no figure."""
    m = re.match(r'\$([\d.]+)\s*(MM|M|K)', text.strip())
    if not m:
        return None
    v = float(m.group(1))
    return v / 1000 if m.group(2) == 'K' else v


def read_lines(path):
    return [l.rstrip('\n').split('|') for l in open(path, encoding='utf-8') if l.strip() and not l.startswith('#')]


def rosters():
    rows = []
    for f in glob.glob(os.path.join(RETRO, 'seasons', '*', '*.ROS')):
        season = int(re.search(r'(\d{4})\.ROS$', f).group(1))
        for line in open(f, encoding='latin-1'):
            p = line.strip().split(',')
            if len(p) >= 6:
                rows.append((season, p[5], p[0], p[2], p[1]))
    r = pd.DataFrame(rows, columns=['season', 'team', 'retro_id', 'first', 'last'])
    r['key'] = (r['first'] + ' ' + r['last']).map(norm)
    r['last_key'] = r['last'].map(norm)
    return r


MANUAL_IDS = {  # names the rules below cannot separate, checked by hand against Retrosheet rosters
    ('Luis Garcia', 'Nationals'): 'garcl006',       # Luis García Jr., not the Astros pitcher Luis Garcia
    ('Luis Garcia Jr.', 'Nationals'): 'garcl006',
    ('Luis García Jr.', 'Nationals'): 'garcl006',
    ('Luis García Jr.', 'Yankees'): 'garcl006',
}


def match_ids(df, ros):
    """Attach a Retrosheet ID to each row using name, club and season."""
    ids, how = [], []
    for r in df.itertuples():
        if (r.player, r.team) in MANUAL_IDS:
            ids.append(MANUAL_IDS[(r.player, r.team)]); how.append('manual')
            continue
        key = norm(r.player)
        # players can miss whole seasons to injury or play abroad, so look back eight years
        seasons = list(range(r.season - 8, r.season + 1))
        cand = ros[(ros['key'] == key) & ros['season'].isin(seasons)]
        if cand['retro_id'].nunique() > 1:
            c2 = cand[cand['team'] == r.team_code]
            cand = c2 if c2['retro_id'].nunique() >= 1 else cand
        if cand['retro_id'].nunique() == 1:
            ids.append(cand['retro_id'].iloc[0]); how.append('name')
            continue
        # fall back to last name plus club in the platform season
        last = key.split(' ')[-1]
        c3 = ros[(ros['last_key'].str.split(' ').str[-1] == last) & (ros['team'] == r.team_code) & ros['season'].isin(seasons)]
        first_initial = key[0]
        c3 = c3[c3['key'].str[0] == first_initial]
        if c3['retro_id'].nunique() == 1:
            ids.append(c3['retro_id'].iloc[0]); how.append('last name and club')
        else:
            ids.append(None); how.append('unmatched')
    df['retro_id'] = ids
    df['match'] = how
    return df


def load_cases():
    rows = []
    for season, url in TRACKER_URL.items():
        for team, player, service, outcome in [l[:4] for l in read_lines(os.path.join(RAW, f'tracker_{season}.txt'))]:
            rows.append(dict(season=season, team=team, player=player, service=float(service), raw=outcome, source=url))
    c = pd.DataFrame(rows)
    c['team_code'] = c['team'].map(TEAM)
    c.loc[(c['team'] == 'Athletics') & (c['season'] <= 2025), 'team_code'] = 'OAK'   # Retrosheet code before 2025
    c['service_class'] = c['service'].astype(int)
    c['salary'] = c['raw'].map(money)
    c['kind'] = np.select([c['raw'].str.startswith('FILED'), c['raw'].str.startswith('EXTENSION'),
                           c['raw'].str.startswith('MULTIYEAR'), c['raw'].str.startswith('SPLIT'),
                           c['raw'].str.startswith('OPTION'), c['raw'].str.startswith('UNKNOWN')],
                          ['filed', 'extension', 'multiyear', 'split', 'option', 'unknown'], 'settled')
    c.loc[c['kind'].isin(['split', 'option']), 'salary'] = c.loc[c['kind'].isin(['split', 'option']), 'raw'].map(
        lambda t: money(t.split(' ', 1)[1]))
    c['terms'] = c['raw'].where(~c['raw'].str.match(r'^\$[\d.]+(MM|K)$'), '')

    f = pd.DataFrame([dict(season=int(a), player=b, player_figure=float(p) if p else None, club_figure=float(q) if q else None,
                           resolution=res, final=float(fin) if fin else None, f_terms=t, f_source=FILING_URL[src])
                      for a, b, p, q, res, fin, t, src in read_lines(os.path.join(RAW, 'filings.txt'))])
    c['pkey'] = c['player'].map(norm)
    f['pkey'] = f['player'].map(norm)
    c = c.merge(f.drop(columns='player'), on=['season', 'pkey'], how='left')
    filed = c['kind'] == 'filed'
    missing = c[filed & c['resolution'].isna()]
    if len(missing):
        sys.exit(f'filed cases without a resolution: {missing[["season", "player"]].values.tolist()}')
    c.loc[filed, 'kind'] = c.loc[filed, 'resolution'].replace({'player_won': 'hearing_player', 'club_won': 'hearing_club',
                                                                 'settled': 'settled_after_filing'})
    c.loc[filed, 'salary'] = c.loc[filed, 'final']
    c.loc[filed, 'terms'] = c.loc[filed, 'f_terms'].fillna('')
    c['outcome_source'] = np.where(filed, c['f_source'], c['source'])
    c = c.drop(columns=['resolution', 'final', 'f_terms', 'f_source', 'pkey', 'raw'])
    # a one-year salary that can be used as a comparable
    c['one_year'] = c['kind'].isin(['settled', 'hearing_player', 'hearing_club', 'settled_after_filing']) & c['salary'].notna()
    return c


def load_2027():
    rows = []
    for l in read_lines(os.path.join(RAW, 'projections_2027.txt')):
        rows.append(dict(season=2027, team=l[0], player=l[1], service=float(l[2]), mlbtr_projection=float(l[3]),
                         note=l[4] if len(l) > 4 else '', source=PROJ_URL))
    e = pd.DataFrame(rows)
    e['team_code'] = e['team'].map(TEAM)
    e['service_class'] = e['service'].astype(int)
    return e


FG_TO_RETRO = {'ARI': 'ARI', 'ATH': 'ATH', 'ATL': 'ATL', 'BAL': 'BAL', 'BOS': 'BOS', 'CHC': 'CHN', 'CHW': 'CHA',
               'CIN': 'CIN', 'CLE': 'CLE', 'COL': 'COL', 'DET': 'DET', 'HOU': 'HOU', 'KCR': 'KCA', 'LAA': 'ANA',
               'LAD': 'LAN', 'MIA': 'MIA', 'MIL': 'MIL', 'MIN': 'MIN', 'NYM': 'NYN', 'NYY': 'NYA', 'PHI': 'PHI',
               'PIT': 'PIT', 'SDP': 'SDN', 'SEA': 'SEA', 'SFG': 'SFN', 'STL': 'SLN', 'TBR': 'TBA', 'TEX': 'TEX',
               'TOR': 'TOR', 'WSN': 'WAS'}
# what each status means for the class: only 'tendered' players are still headed for a 2027 salary negotiation
OPEN = {'tendered'}
SIGNED = {'settled', 'extended', 'option'}


def load_moves(elig):
    """Attach each player's status as of Dec. 27, 2026. A player with no reported move was tendered and is unsigned."""
    src = {l[0]: dict(publisher=l[1], title=l[2], date=l[3], url=l[4])
           for l in read_lines(os.path.join(RAW, 'class_moves_sources.txt'))}
    mv = pd.DataFrame([dict(pkey=norm(l[0]), status=l[1], new_team=l[2], agreed_salary=float(l[3]) if l[3] else np.nan,
                            terms=l[4], status_date=l[5], status_source=src[l[6]]['url'])
                       for l in read_lines(os.path.join(RAW, 'class_moves_2027.txt'))])
    if mv.pkey.duplicated().any():
        sys.exit(f'player listed twice in class_moves_2027.txt: {mv[mv.pkey.duplicated()].pkey.tolist()}')
    e = elig.assign(pkey=elig['player'].map(norm)).merge(mv, on='pkey', how='left')
    unknown = set(mv.pkey) - set(e.pkey)
    if unknown:
        sys.exit(f'moves for players not in the 2027 class: {sorted(unknown)}')
    traded = e['status'] == 'traded'
    e.loc[traded, 'status'] = 'tendered'                        # a trade moves the player but he is still unsigned
    e['status'] = e['status'].fillna('tendered')
    e['current_team_code'] = e['new_team'].map(FG_TO_RETRO).fillna(e['team_code'])
    e['moved'] = e['current_team_code'] != e['team_code']
    e['in_open_class'] = e['status'].isin(OPEN)
    e['terms'] = e['terms'].fillna('')
    e['status_date'] = e['status_date'].fillna('')
    e['status_source'] = e['status_source'].fillna('')
    return e.drop(columns=['pkey', 'new_team'])


STAT = ['B_G', 'B_PA', 'B_AB', 'B_R', 'B_H', 'B_2B', 'B_3B', 'B_HR', 'B_RBI', 'B_BB', 'B_IBB', 'B_SO', 'B_HP', 'B_SH',
        'B_SF', 'B_SB', 'B_CS', 'P_G', 'P_GS', 'P_GF', 'P_W', 'P_L', 'P_SV', 'P_HLD', 'P_OUT', 'P_TBF', 'P_R', 'P_ER',
        'P_H', 'P_HR', 'P_BB', 'P_SO', 'P_HP', 'F_P_G', 'F_C_G', 'F_1B_G', 'F_2B_G', 'F_3B_G', 'F_SS_G', 'F_LF_G',
        'F_CF_G', 'F_RF_G', 'B_G_DH']


def all_seasons():
    frames = [pd.read_csv(f) for f in sorted(glob.glob(os.path.join(DATA, 'seasons', 'stats_????.csv')))]
    return pd.concat(frames, ignore_index=True)


def lines_for(people, seasons_df):
    """Platform season (the year before the case) and career totals through that season."""
    s = seasons_df.rename(columns={'PLAYER_ID': 'retro_id', 'SEASON': 'year'})
    plat = people[['retro_id', 'season']].drop_duplicates().assign(year=lambda d: d['season'] - 1)
    platform = plat.merge(s[['retro_id', 'year'] + STAT], on=['retro_id', 'year'], how='left').fillna(0)
    car = people[['retro_id', 'season']].drop_duplicates().merge(s[['retro_id', 'year'] + STAT], on='retro_id')
    car = car[car['year'] <= car['season'] - 1]
    n = car.groupby(['retro_id', 'season'])['year'].nunique().rename('seasons')
    car = car.groupby(['retro_id', 'season'], as_index=False)[STAT].sum().merge(n.reset_index(), on=['retro_id', 'season'])
    return platform.drop(columns='year'), car


def role(platform, career):
    """Pitcher or hitter, and starter or reliever, from the platform season and career."""
    p = platform.set_index(['retro_id', 'season'])
    c = career.set_index(['retro_id', 'season']).reindex(p.index).fillna(0)
    out = pd.DataFrame(index=p.index)
    # a pitcher has more career batters faced than plate appearances (two-way players count as hitters)
    pitched = c['P_TBF'] > c['B_PA']
    # the platform season decides unless the pitcher barely pitched (injury), then the career does
    gs_share = np.where(p['P_G'] >= 5, p['P_GS'] / p['P_G'].clip(lower=1), c['P_GS'] / c['P_G'].clip(lower=1))
    out['role'] = np.where(pitched, np.where(gs_share >= 0.5, 'SP', 'RP'), 'H')
    fld = ['F_C_G', 'F_1B_G', 'F_2B_G', 'F_3B_G', 'F_SS_G', 'F_LF_G', 'F_CF_G', 'F_RF_G', 'B_G_DH']
    names = ['C', '1B', '2B', '3B', 'SS', 'LF', 'CF', 'RF', 'DH']
    games = c[fld].values
    out['position'] = np.where(out['role'] == 'H', [names[i] for i in games.argmax(axis=1)], out['role'])
    return out.reset_index()


def main():
    ros = rosters()
    cases = match_ids(load_cases(), ros)
    elig = load_moves(match_ids(load_2027(), ros))
    people = pd.concat([cases[['retro_id', 'season']], elig[['retro_id', 'season']]]).dropna()
    seasons_df = all_seasons()
    platform, career = lines_for(people, seasons_df)
    roles = role(platform, career)

    # prior arbitration salary: the same player's one-year salary in the previous class
    prior = cases[cases['salary'].notna()][['retro_id', 'season', 'salary']].rename(columns={'salary': 'prior_arb_salary'})
    prior['season'] += 1
    cases = cases.merge(prior, on=['retro_id', 'season'], how='left')
    elig = elig.merge(prior, on=['retro_id', 'season'], how='left')
    # 2026 salaries for the 2027 class come straight from the 2026 tracker
    seen_before = cases[['retro_id', 'season']].assign(season=lambda d: d['season'] + 1).drop_duplicates()
    ft = ~cases.set_index(['retro_id', 'season']).index.isin(seen_before.set_index(['retro_id', 'season']).index)
    cases['first_time'] = pd.Series(ft, index=cases.index).astype('object')
    cases.loc[cases['season'] == 2023, 'first_time'] = None            # no 2022 class in the data
    elig['first_time'] = ~elig.set_index(['retro_id', 'season']).index.isin(seen_before.set_index(['retro_id', 'season']).index)

    proj26 = pd.DataFrame([dict(pkey=norm(l[1]), team=l[0], mlbtr_projection=float(l[3]))
                           for l in read_lines(os.path.join(RAW, 'projections_2026.txt'))])
    cases['pkey'] = cases['player'].map(norm)
    proj26 = proj26.drop_duplicates('pkey', keep=False)            # drop the rare name shared by two players
    cases = cases.merge(proj26[['pkey', 'mlbtr_projection']].assign(season=2026), on=['pkey', 'season'], how='left')
    cases = cases.drop(columns='pkey')
    cases = cases.merge(roles, on=['retro_id', 'season'], how='left')
    elig = elig.merge(roles, on=['retro_id', 'season'], how='left')

    unmatched = pd.concat([cases[cases['retro_id'].isna()][['season', 'player', 'team']],
                           elig[elig['retro_id'].isna()][['season', 'player', 'team']]])
    con = sqlite3.connect(os.path.join(DATA, 'arbitration.sqlite'))
    cases.to_sql('cases', con, if_exists='replace', index=False)
    elig.to_sql('eligible_2027', con, if_exists='replace', index=False)
    platform.to_sql('platform_stats', con, if_exists='replace', index=False)
    career.to_sql('career_stats', con, if_exists='replace', index=False)
    unmatched.to_sql('unmatched_names', con, if_exists='replace', index=False)
    con.close()
    cases.to_csv(os.path.join(DATA, 'arbitration_cases.csv'), index=False)
    elig.to_csv(os.path.join(DATA, 'eligible_2027.csv'), index=False)
    print(f'{len(cases)} cases 2023-2026 ({int(cases["one_year"].sum())} one-year salaries), '
          f'{len(elig)} eligible for 2027, {len(unmatched)} names unmatched')
    if len(unmatched):
        print(unmatched.to_string(index=False))


if __name__ == '__main__':
    main()
