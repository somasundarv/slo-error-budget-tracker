from datetime import datetime, timedelta

from slo_error_budget_tracker.budget import (
    burn_rate,
    classify_severity,
    consumed_fraction,
    estimate_hours_to_exhaustion,
)
from slo_error_budget_tracker.sli import SLIPoint

START = datetime(2026, 3, 1, 0, 0)


def _hourly(bad_per_hour: list[int], total: int = 1000) -> list[SLIPoint]:
    return [SLIPoint(timestamp=START + timedelta(hours=i), total_requests=total, bad_requests=b) for i, b in enumerate(bad_per_hour)]


def test_burn_rate_one_means_exactly_sustainable():
    # SLO 99% -> allowed error rate 1%. 1% error rate over the window -> burn rate 1.0
    points = _hourly([10, 10, 10])
    as_of = points[-1].timestamp
    rate = burn_rate(points, as_of, hours=3, slo_target_percent=99.0)
    assert round(rate, 6) == 1.0


def test_burn_rate_scales_with_error_rate():
    points = _hourly([50, 50, 50])  # 5% error rate
    as_of = points[-1].timestamp
    rate = burn_rate(points, as_of, hours=3, slo_target_percent=99.9)  # allowed = 0.1%
    assert round(rate, 6) == 50.0


def test_burn_rate_none_when_no_requests_in_window():
    points = _hourly([0])
    as_of = points[-1].timestamp + timedelta(hours=10)  # window with no data
    assert burn_rate(points, as_of, hours=1, slo_target_percent=99.9) is None


def test_consumed_fraction_caps_to_data_present():
    points = _hourly([0, 0, 10])  # only the last hour has errors
    as_of = points[-1].timestamp
    consumed = consumed_fraction(points, as_of, window_days=1, slo_target_percent=99.0)
    # total=3000, allowed=3000*0.01=30, bad=10 -> 10/30
    assert round(consumed, 3) == round(10 / 30, 3)


def test_classify_severity_thresholds():
    assert classify_severity(20.0, 20.0) == "critical"
    assert classify_severity(8.0, 8.0) == "warning"
    assert classify_severity(1.0, 1.0) == "ok"
    assert classify_severity(None, 5.0) == "unknown"


def test_classify_severity_requires_both_windows_to_agree():
    # short window spiking but long window calm -> not yet critical, filters blips
    assert classify_severity(20.0, 1.0) == "ok"


def test_estimate_hours_to_exhaustion_zero_when_already_exhausted():
    assert estimate_hours_to_exhaustion(consumed=1.2, long_burn=5.0, window_days=30) == 0.0


def test_estimate_hours_to_exhaustion_none_when_burn_not_sustained():
    assert estimate_hours_to_exhaustion(consumed=0.3, long_burn=0.5, window_days=30) is None
