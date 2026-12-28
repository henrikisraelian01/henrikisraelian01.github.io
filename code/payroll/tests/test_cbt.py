import cbt


def test_dodgers_2025_bill_matches_ap():
    # AP via CBS Sports, Dec. 19, 2025: payroll $417,341,608, tax $169,375,768
    assert int(cbt.tax(417_341_608, cbt.THRESHOLDS[2025], 3)) == 169_375_768


def test_under_threshold_owes_nothing():
    assert cbt.tax(240e6, 241e6, 3) == 0


def test_first_time_payor_first_tier():
    assert cbt.tax(251e6, 241e6, 1) == 2e6


def test_tier_lines_2026():
    assert cbt.tiers(cbt.THRESHOLDS[2026]) == [244e6, 264e6, 284e6, 304e6]


def test_status_resets_after_a_year_under():
    assert cbt.next_status(3, False) == 1
    assert cbt.next_status(1, True) == 2
    assert cbt.next_status(3, True) == 3
