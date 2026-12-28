"""Competitive Balance Tax under the 2022-26 Basic Agreement (Article XXIII).

Sources
- Thresholds 2022-26: MLB.com glossary, "Competitive Balance Tax"
  https://www.mlb.com/glossary/transactions/competitive-balance-tax
- Rates and surcharges: Baseball America, "Guide To The New CBA" (March 2022)
  https://www.baseballamerica.com/?p=46433
- Check value: AP via CBS Sports, Dec. 19, 2025. Dodgers 2025 CBT payroll
  $417,341,608 and tax $169,375,768.
"""

THRESHOLDS = {2022: 230e6, 2023: 233e6, 2024: 237e6, 2025: 241e6, 2026: 244e6}

# Each tier starts this many dollars over the base threshold.
TIER_STARTS = [0, 20e6, 40e6, 60e6]

# Marginal rate in each tier, by payor status.
# Status 1 is a first-time payor, 2 is the second straight year and 3 is three or more.
RATES = {
    1: [0.20, 0.32, 0.625, 0.80],
    2: [0.30, 0.42, 0.75, 0.90],
    3: [0.50, 0.62, 0.95, 1.10],
}


def tax(payroll, threshold, status):
    """Tax owed on a CBT payroll. status is 1, 2 or 3 (three or more straight years)."""
    over = payroll - threshold
    if over <= 0:
        return 0.0
    rates = RATES[min(max(int(status), 1), 3)]
    owed = 0.0
    for i, start in enumerate(TIER_STARTS):
        end = TIER_STARTS[i + 1] if i + 1 < len(TIER_STARTS) else float('inf')
        if over > start:
            owed += (min(over, end) - start) * rates[i]
    return owed


def next_status(prev_status, paid_this_year):
    """Payor status for the following season. Dropping under the base threshold resets it."""
    if not paid_this_year:
        return 1
    return min(prev_status + 1, 3)


def tiers(threshold):
    """The four tier lines for a season, for charts."""
    return [threshold + s for s in TIER_STARTS]
