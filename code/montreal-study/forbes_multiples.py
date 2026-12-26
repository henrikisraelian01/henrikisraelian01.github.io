"""Forbes 2026 MLB valuations: value-to-revenue multiples used in the owner-return test.
Source: Forbes MLB valuations 2026 (values in US$ billions, 2025-season revenue in US$ millions)."""
import pandas as pd
from pathlib import Path
HERE = Path(__file__).resolve().parent
F = [('New York Yankees', 8.5, 710), ('Los Angeles Dodgers', 7.8, 850), ('Boston Red Sox', 5.25, 567), ('Chicago Cubs', 5.0, 599),
     ('San Francisco Giants', 4.05, 477), ('New York Mets', 3.5, 553), ('Philadelphia Phillies', 3.4, 539), ('Atlanta Braves', 3.35, 524),
     ('Houston Astros', 3.2, 464), ('San Diego Padres', 3.1, 452), ('Los Angeles Angels', 2.8, 377), ('St. Louis Cardinals', 2.75, 350),
     ('Texas Rangers', 2.7, 398), ('Toronto Blue Jays', 2.5, 445), ('Seattle Mariners', 2.35, 390), ('Washington Nationals', 2.15, 215),
     ('Baltimore Orioles', 2.1, 355), ('Athletics', 2.0, 320), ('Arizona Diamondbacks', 1.96, 234), ('Chicago White Sox', 1.94, 239),
     ('Milwaukee Brewers', 1.9, 354), ('Detroit Tigers', 1.8, 363), ('Minnesota Twins', 1.71, 315), ('Tampa Bay Rays', 1.7, 290),
     ('Colorado Rockies', 1.68, 319), ('Cleveland Guardians', 1.68, 337), ('Kansas City Royals', 1.64, 330), ('Pittsburgh Pirates', 1.62, 330),
     ('Cincinnati Reds', 1.6, 336), ('Miami Marlins', 1.5, 320)]
d = pd.DataFrame(F, columns=['team', 'value_bn', 'revenue_m']); d['mult'] = d.value_bn * 1000 / d.revenue_m
d.to_csv(HERE / 'forbes_2026.csv', index=False)
low = d.nsmallest(10, 'value_bn')
print('average value $%.3fB | median revenue $%.0fM | median multiple %.2fx | ten least valuable %.2fx' % (d.value_bn.mean(), d.revenue_m.median(), d.mult.median(), low.mult.median()))
