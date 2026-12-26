-- 1. Expos attendance by era, weighted by home games, with average NL rank
SELECT CASE WHEN year <= 1976 THEN '1 Jarry Park 1969-76'
            WHEN year <= 1993 THEN '2 Olympic Stadium 1977-93'
            WHEN year = 1994  THEN '3 Strike season 1994'
            ELSE '4 After the strike 1995-2004' END            AS era,
       COUNT(*)                                                 AS seasons,
       ROUND(SUM(attendance) * 1.0 / SUM(Ghome))                AS per_game,
       ROUND(SUM(attendance) * 1.0 / SUM(nl_apg * Ghome), 3)    AS share_of_nl_avg,
       ROUND(AVG(nl_rank), 1)                                   AS avg_nl_rank
FROM expos_seasons
WHERE team = 'MON'
GROUP BY era
ORDER BY era;

-- 2. Seasons the Expos finished last in NL attendance, with their record
SELECT year, W, L, ROUND(apg) AS per_game, CAST(nl_rank AS INT) AS nl_rank, CAST(nl_teams AS INT) AS teams
FROM expos_seasons
WHERE team = 'MON' AND nl_rank = nl_teams
ORDER BY year;

-- 3. Payroll: Expos rank each season and a running count of bottom-five finishes
SELECT year, ROUND(payroll / 1e6, 1) AS payroll_m, CAST("rank" AS INT) AS mlb_rank, CAST(teams AS INT) AS teams,
       SUM(CASE WHEN "rank" > teams - 5 THEN 1 ELSE 0 END) OVER (ORDER BY year) AS bottom5_running
FROM payroll_ranks
WHERE team = 'MON'
ORDER BY year;

-- 4. Montreal's population against the 27 MLB metro areas
SELECT market, pop, clubs, RANK() OVER (ORDER BY pop DESC) AS pop_rank
FROM (SELECT market, pop, clubs FROM mlb_markets
      UNION ALL
      SELECT 'Montreal (candidate)', pop, 0 FROM markets WHERE market = 'Montreal')
ORDER BY pop DESC;

-- 5. Expansion clubs: attendance against the MLB average, season by season
SELECT season, ROUND(AVG(rel), 3) AS mean_rel, ROUND(MIN(rel), 3) AS low, ROUND(MAX(rel), 3) AS high, COUNT(*) AS clubs
FROM curves
WHERE club LIKE '%199%'
GROUP BY season
ORDER BY season;

-- 6. Forbes 2026: value-to-revenue multiple for the ten least valuable clubs
SELECT team, value_bn, revenue_m, ROUND(mult, 2) AS multiple
FROM forbes_2026
ORDER BY value_bn
LIMIT 10;

-- 7. Exhibition crowds at Olympic Stadium
SELECT year, opponent, game1, game2, total FROM exhibitions ORDER BY year;
