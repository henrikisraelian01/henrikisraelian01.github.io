"""Build the player and club data from the raw source files.

Inputs (data/raw/):
  fg/<CLUB>.txt                  FanGraphs RosterResource depth chart rows (every player in the organization)
  mlb40/<CLUB>.txt               MLB.com 40-man roster (decides who is on the 40-man)
  arb_estimates_2027.json        the arbitration database's 2027 class (status, estimate, Super Two)
  fangraphs_breakdown_2027.txt   2027 tax payroll by club
  cbt_2026_payors.txt            repeat-payor status for 2027
Outputs (data/):
  players.json, clubs.json, build_report.json
"""
import json, re, sys, unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / 'data' / 'raw'

CLUBS = [  # code, short, full name, league, division, FanGraphs slug
    ('ARI', 'Diamondbacks', 'Arizona Diamondbacks', 'NL', 'West', 'diamondbacks'), ('ATH', 'Athletics', 'Athletics', 'AL', 'West', 'athletics'),
    ('ATL', 'Braves', 'Atlanta Braves', 'NL', 'East', 'braves'), ('BAL', 'Orioles', 'Baltimore Orioles', 'AL', 'East', 'orioles'),
    ('BOS', 'Red Sox', 'Boston Red Sox', 'AL', 'East', 'red-sox'), ('CHC', 'Cubs', 'Chicago Cubs', 'NL', 'Central', 'cubs'),
    ('CHW', 'White Sox', 'Chicago White Sox', 'AL', 'Central', 'white-sox'), ('CIN', 'Reds', 'Cincinnati Reds', 'NL', 'Central', 'reds'),
    ('CLE', 'Guardians', 'Cleveland Guardians', 'AL', 'Central', 'guardians'), ('COL', 'Rockies', 'Colorado Rockies', 'NL', 'West', 'rockies'),
    ('DET', 'Tigers', 'Detroit Tigers', 'AL', 'Central', 'tigers'), ('HOU', 'Astros', 'Houston Astros', 'AL', 'West', 'astros'),
    ('KCR', 'Royals', 'Kansas City Royals', 'AL', 'Central', 'royals'), ('LAA', 'Angels', 'Los Angeles Angels', 'AL', 'West', 'angels'),
    ('LAD', 'Dodgers', 'Los Angeles Dodgers', 'NL', 'West', 'dodgers'), ('MIA', 'Marlins', 'Miami Marlins', 'NL', 'East', 'marlins'),
    ('MIL', 'Brewers', 'Milwaukee Brewers', 'NL', 'Central', 'brewers'), ('MIN', 'Twins', 'Minnesota Twins', 'AL', 'Central', 'twins'),
    ('NYM', 'Mets', 'New York Mets', 'NL', 'East', 'mets'), ('NYY', 'Yankees', 'New York Yankees', 'AL', 'East', 'yankees'),
    ('PHI', 'Phillies', 'Philadelphia Phillies', 'NL', 'East', 'phillies'), ('PIT', 'Pirates', 'Pittsburgh Pirates', 'NL', 'Central', 'pirates'),
    ('SDP', 'Padres', 'San Diego Padres', 'NL', 'West', 'padres'), ('SEA', 'Mariners', 'Seattle Mariners', 'AL', 'West', 'mariners'),
    ('SFG', 'Giants', 'San Francisco Giants', 'NL', 'West', 'giants'), ('STL', 'Cardinals', 'St. Louis Cardinals', 'NL', 'Central', 'cardinals'),
    ('TBR', 'Rays', 'Tampa Bay Rays', 'AL', 'East', 'rays'), ('TEX', 'Rangers', 'Texas Rangers', 'AL', 'West', 'rangers'),
    ('TOR', 'Blue Jays', 'Toronto Blue Jays', 'AL', 'East', 'blue-jays'), ('WSN', 'Nationals', 'Washington Nationals', 'NL', 'East', 'nationals'),
]
# affiliate directory from Henrik's original tool (Triple-A, Double-A, High-A, Single-A, complex)
AFFILIATES = {
    'BAL': 'Norfolk Tides|Chesapeake Baysox|Frederick Keys|Delmarva Shorebirds|FCL Orioles', 'BOS': 'Worcester Red Sox|Portland Sea Dogs|Greenville Drive|Salem RidgeYaks|FCL Red Sox',
    'NYY': 'SWB RailRiders|Somerset Patriots|Hudson Valley Renegades|Tampa Tarpons|FCL Yankees', 'TBR': 'Durham Bulls|Montgomery Biscuits|Bowling Green Hot Rods|Charleston RiverDogs|FCL Rays',
    'TOR': 'Buffalo Bisons|NH Fisher Cats|Vancouver Canadians|Dunedin Blue Jays|FCL Blue Jays', 'CHW': 'Charlotte Knights|Birmingham Barons|Winston-Salem Dash|Kannapolis Cannon Ballers|ACL White Sox',
    'CLE': 'Columbus Clippers|Akron RubberDucks|Lake County Captains|Lynchburg Hillcats|ACL Guardians', 'DET': 'Toledo Mud Hens|Erie SeaWolves|West Michigan Whitecaps|Lakeland Flying Tigers|FCL Tigers',
    'KCR': 'Omaha Storm Chasers|NW Arkansas Naturals|Quad Cities River Bandits|Columbia Fireflies|ACL Royals', 'MIN': 'St. Paul Saints|Wichita Wind Surge|Cedar Rapids Kernels|Fort Myers Mighty Mussels|FCL Twins',
    'ATH': 'Las Vegas Aviators|Midland RockHounds|Lansing Lugnuts|Stockton Ports|ACL Athletics', 'HOU': 'Sugar Land Space Cowboys|Corpus Christi Hooks|Asheville Tourists|Fayetteville Woodpeckers|FCL Astros',
    'LAA': 'Salt Lake Bees|Rocket City Trash Pandas|Tri-City Dust Devils|Rancho Cucamonga Quakes|ACL Angels', 'SEA': 'Tacoma Rainiers|Arkansas Travelers|Everett AquaSox|Inland Empire 66ers|ACL Mariners',
    'TEX': 'Round Rock Express|Frisco RoughRiders|Hub City Spartanburgers|Hickory Crawdads|ACL Rangers', 'ATL': 'Gwinnett Stripers|Columbus Clingstones|Rome Emperors|Augusta GreenJackets|FCL Braves',
    'MIA': 'Jacksonville Jumbo Shrimp|Pensacola Blue Wahoos|Beloit Sky Carp|Jupiter Hammerheads|FCL Marlins', 'NYM': 'Syracuse Mets|Binghamton Rumble Ponies|Brooklyn Cyclones|St. Lucie Mets|FCL Mets',
    'PHI': 'Lehigh Valley IronPigs|Reading Fightin Phils|Jersey Shore BlueClaws|Clearwater Threshers|FCL Phillies', 'WSN': 'Rochester Red Wings|Harrisburg Senators|Wilmington Blue Rocks|Fredericksburg Nationals|FCL Nationals',
    'CHC': 'Iowa Cubs|Knoxville Smokies|South Bend Cubs|Myrtle Beach Pelicans|ACL Cubs', 'CIN': 'Louisville Bats|Chattanooga Lookouts|Dayton Dragons|Daytona Tortugas|ACL Reds',
    'MIL': 'Nashville Sounds|Biloxi Shuckers|Wisconsin Timber Rattlers|Wilson Warbirds|ACL Brewers', 'PIT': 'Indianapolis Indians|Altoona Curve|Greensboro Grasshoppers|Bradenton Marauders|FCL Pirates',
    'STL': 'Memphis Redbirds|Springfield Cardinals|Peoria Chiefs|Palm Beach Cardinals|FCL Cardinals', 'ARI': 'Reno Aces|Amarillo Sod Poodles|Hillsboro Hops|Visalia Rawhide|ACL D-backs',
    'COL': 'Albuquerque Isotopes|Hartford Yard Goats|Spokane Indians|Fresno Grizzlies|ACL Rockies', 'LAD': 'OKC Comets|Tulsa Drillers|Great Lakes Loons|Ontario Tower Buzzers|ACL Dodgers',
    'SDP': 'El Paso Chihuahuas|San Antonio Missions|Fort Wayne TinCaps|Lake Elsinore Storm|ACL Padres', 'SFG': 'Sacramento River Cats|Richmond Flying Squirrels|Eugene Emeralds|San Jose Giants|ACL Giants',
}
ARB_TEAM = {'Diamondbacks': 'ARI', 'Athletics': 'ATH', 'Braves': 'ATL', 'Orioles': 'BAL', 'Red Sox': 'BOS', 'Cubs': 'CHC', 'White Sox': 'CHW', 'Reds': 'CIN',
            'Guardians': 'CLE', 'Rockies': 'COL', 'Tigers': 'DET', 'Astros': 'HOU', 'Royals': 'KCR', 'Angels': 'LAA', 'Dodgers': 'LAD', 'Marlins': 'MIA',
            'Brewers': 'MIL', 'Twins': 'MIN', 'Mets': 'NYM', 'Yankees': 'NYY', 'Phillies': 'PHI', 'Pirates': 'PIT', 'Padres': 'SDP', 'Mariners': 'SEA',
            'Giants': 'SFG', 'Cardinals': 'STL', 'Rays': 'TBR', 'Rangers': 'TEX', 'Blue Jays': 'TOR', 'Nationals': 'WSN'}
RETRO = {'ANA': 'LAA', 'CHA': 'CHW', 'CHN': 'CHC', 'KCA': 'KCR', 'LAN': 'LAD', 'NYA': 'NYY', 'NYN': 'NYM', 'SDN': 'SDP', 'SFN': 'SFG', 'SLN': 'STL', 'TBA': 'TBR', 'WAS': 'WSN'}


def norm(name):
    s = unicodedata.normalize('NFKD', name).encode('ascii', 'ignore').decode()
    s = re.sub(r'\b(jr|sr|ii|iii|iv)\b\.?', '', s.lower())
    return re.sub(r'[^a-z]', '', s)


def read_rows(path):
    rows = []
    for line in path.read_text(encoding='utf-8').splitlines():
        if not line.strip() or line.startswith('#'):
            continue
        rows.append([c.strip() for c in line.split('|')])
    return rows


def header_source(path):
    for line in path.read_text(encoding='utf-8').splitlines():
        if line.startswith('# source:'):
            return line[len('# source:'):].strip()
    return ''


def main():
    report = {'clubs_loaded': [], 'clubs_missing': [], 'warnings': []}
    arb = json.loads((RAW / 'arb_estimates_2027.json').read_text())
    arb_by = {}
    for r in arb:
        code = RETRO.get(r.get('current_team_code') or '', r.get('current_team_code')) or ARB_TEAM.get(r['team'])
        arb_by[(code, norm(r['player']))] = r
        arb_by.setdefault(('*', norm(r['player'])), r)
    cbt = {}
    for line in (RAW / 'fangraphs_breakdown_2027.txt').read_text().splitlines():
        if line.startswith('#') or not line.strip():
            continue
        f = line.split('|')
        cbt[f[0]] = float(f[2])
    payor = {}
    for line in (RAW / 'cbt_2026_payors.txt').read_text().splitlines():
        if line.startswith('#') or not line.strip():
            continue
        f = line.split('|')
        payor[f[0]] = int(f[4])

    players, clubs = [], []
    for code, short, full, lg, div, slug in CLUBS:
        aff = AFFILIATES[code].split('|')
        club = {'code': code, 'short': short, 'name': full, 'league': lg, 'division': div,
                'affiliates': {'AAA': aff[0], 'AA': aff[1], 'A+': aff[2], 'A': aff[3], 'Rk': aff[4]},
                'cbtPayroll': round(cbt[code] * 1e6) if code in cbt else None, 'payorStatus': payor.get(code, 1),
                'loaded': False, 'fgSource': '', 'fortySource': ''}
        fg_path, m40_path = RAW / 'fg' / f'{code}.txt', RAW / 'mlb40' / f'{code}.txt'
        if not fg_path.exists() or not m40_path.exists():
            report['clubs_missing'].append(code)
            clubs.append(club)
            continue
        club['loaded'] = True
        club['fgSource'], club['fortySource'] = header_source(fg_path), header_source(m40_path)
        forty = {norm(r[1]): r for r in read_rows(m40_path)}
        seen = set()
        for r in read_rows(fg_path):
            if len(r) >= 13 and r[2] == '':  # an empty jersey-number column slipped in after POS
                r = r[:2] + r[3:]
            r = [('' if c in ('-', '—') else c) for c in (r + [''] * 12)[:12]]
            level, pos, name, bt, age, how, opt, mls, signed, steam, rd, pick = r
            name = re.sub(r'\s*\((NRI|AFL|IL|R5)\)\s*$', '', name)  # drop page annotations
            if not re.fullmatch(r'\d{4}|[A-Z]{3} \d{4}', signed or ''):
                signed = ''
            key = norm(name)
            if key in seen:
                continue
            seen.add(key)
            on40 = key in forty
            if level == 'DFA':
                status = 'DFA'
                on40 = False
            elif on40:
                status = 'ACTIVE' if level == 'MLB' else ('INJURED' if level == 'Inj' else 'OPTIONED')
            else:
                status = 'MILB'
            if level == 'MLB' and not on40:
                report['warnings'].append(f'{code}: {name} projected on the MLB roster but not on the 40-man (non-roster player)')
            fg_r5 = opt if re.fullmatch(r"R5|Dec'\d{2}", opt) else ''
            m_s = re.fullmatch(r'(\d+)\.(\d{3})', mls)
            if m_s and int(m_s.group(2)) >= 172:  # a full season is 172 days, so Y.172 is really Y+1.000
                report['warnings'].append(f'{code}: {name} service listed as {mls}, read as {int(m_s.group(1)) + 1}.000')
                mls = f'{int(m_s.group(1)) + 1}.000'
            if opt in ('0', '1', '2', '3', '4'):
                options = int(opt)
            elif opt == 'n/a':
                options = 'n/a'
            else:
                options = None
            # arbitration status only means something for players on (or just designated off) the 40-man
            a = (arb_by.get((code, key)) or arb_by.get(('*', key))) if (on40 or status == 'DFA') else None
            p = {
                'id': f'{code}-{key}', 'club': code, 'name': name, 'pos': pos, 'bt': bt,
                'age': float(age) if re.fullmatch(r'\d+(\.\d+)?', age) else None,
                'dob': forty[key][4] if on40 and len(forty[key]) > 4 else '',
                'number': forty[key][2] if on40 else '',
                'level': level, 'on40': on40, 'status': status, 'optionsLeft': options,
                'mls': mls if re.fullmatch(r'\d+\.\d{3}', mls) else '',
                'fgRule5': fg_r5, 'signed': signed, 'signTeam': steam, 'rd': rd, 'pick': pick, 'how': how,
                'timesOptioned': 0, 'rule5Pick': False,
                'twoWay': bool(on40 and forty[key][0] == 'TWP'),  # MLB.com lists designated two-way players under TWP
                'superTwo': (a is not None and str(a['service']).startswith('2.')) if a else None,
                'arbStatus': a['status'] if a else '', 'arbEstimate': (a.get('agreed_salary') or a.get('blended')) if a else None,
                'source': 'FanGraphs RosterResource; 40-man per MLB.com' + ('; arbitration class per MLB Trade Rumors' if a else ''),
            }
            players.append(p)
        missing = [r[1] for k, r in forty.items() if k not in seen]
        for nm in missing:
            report['warnings'].append(f'{code}: {nm} is on the MLB.com 40-man but not on the FanGraphs page')
        n40 = sum(1 for p in players if p['club'] == code and p['on40'])
        if n40 != len(forty):
            report['warnings'].append(f'{code}: matched {n40} of {len(forty)} 40-man players')
        club['counts'] = {'org': sum(1 for p in players if p['club'] == code), 'forty': n40}
        report['clubs_loaded'].append(code)
        clubs.append(club)

    (ROOT / 'data' / 'players.json').write_text(json.dumps(players, ensure_ascii=False))
    (ROOT / 'data' / 'clubs.json').write_text(json.dumps(clubs, ensure_ascii=False, indent=1))
    report['players'] = len(players)
    (ROOT / 'data' / 'build_report.json').write_text(json.dumps(report, indent=1))
    print(json.dumps({k: (v if k != 'warnings' else v[:20]) for k, v in report.items()}, indent=1))


if __name__ == '__main__':
    main()
