from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta

from .catalog import SLO
from .sli import SLIPoint


@dataclass
class BudgetStatus:
    consumed_fraction: float  # cumulative budget consumed over the SLO window; >=1.0 means exhausted
    short_burn_rate: float
    long_burn_rate: float
    severity: str  # "critical" | "warning" | "ok" | "unknown"
    hours_to_exhaustion: float | None


def _window_points(points: list[SLIPoint], as_of: datetime, hours: float) -> list[SLIPoint]:
    cutoff = as_of - timedelta(hours=hours)
    return [p for p in points if cutoff < p.timestamp <= as_of]


def burn_rate(points: list[SLIPoint], as_of: datetime, hours: float, slo_target_percent: float) -> float | None:
    """How many times faster than sustainable the error budget is being consumed.

    1.0 = consuming exactly at the rate that exhausts the budget right at the
    end of the SLO window if sustained. >1.0 = will exhaust early.
    """
    window = _window_points(points, as_of, hours)
    total = sum(p.total_requests for p in window)
    if total == 0:
        return None
    bad = sum(p.bad_requests for p in window)
    error_rate = bad / total
    allowed_error_rate = 1 - slo_target_percent / 100
    if allowed_error_rate <= 0:
        return float("inf") if error_rate > 0 else 0.0
    return error_rate / allowed_error_rate


def consumed_fraction(points: list[SLIPoint], as_of: datetime, window_days: int, slo_target_percent: float) -> float:
    window = _window_points(points, as_of, window_days * 24)
    total = sum(p.total_requests for p in window)
    if total == 0:
        return 0.0
    bad = sum(p.bad_requests for p in window)
    allowed_errors = total * (1 - slo_target_percent / 100)
    if allowed_errors <= 0:
        return float("inf") if bad > 0 else 0.0
    return bad / allowed_errors


def classify_severity(short_burn: float | None, long_burn: float | None) -> str:
    """Google SRE workbook style: both windows must agree before alerting, to filter blips."""
    if short_burn is None or long_burn is None:
        return "unknown"
    effective = min(short_burn, long_burn)
    if effective >= 14.4:
        return "critical"
    if effective >= 6:
        return "warning"
    return "ok"


def estimate_hours_to_exhaustion(consumed: float, long_burn: float | None, window_days: int) -> float | None:
    if consumed >= 1.0:
        return 0.0
    if long_burn is None or long_burn <= 1.0:
        return None
    remaining_fraction = 1.0 - consumed
    window_hours = window_days * 24
    return round(remaining_fraction * window_hours / long_burn, 1)


def compute_budget_status(
    slo: SLO,
    points: list[SLIPoint],
    as_of: datetime,
    short_window_hours: float = 1.0,
    long_window_hours: float = 6.0,
) -> BudgetStatus:
    consumed = consumed_fraction(points, as_of, slo.window_days, slo.slo_target_percent)
    short_burn = burn_rate(points, as_of, short_window_hours, slo.slo_target_percent)
    long_burn = burn_rate(points, as_of, long_window_hours, slo.slo_target_percent)
    severity = "critical" if consumed >= 1.0 else classify_severity(short_burn, long_burn)
    hours_left = estimate_hours_to_exhaustion(consumed, long_burn, slo.window_days)
    return BudgetStatus(consumed, short_burn or 0.0, long_burn or 0.0, severity, hours_left)
