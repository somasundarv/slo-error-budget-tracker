from pathlib import Path

from slo_error_budget_tracker.analyzer import analyze
from slo_error_budget_tracker.catalog import load_catalog

EXAMPLES = Path(__file__).resolve().parent.parent / "examples"


def test_end_to_end_example_fixtures_cover_all_three_severities():
    slos = load_catalog(EXAMPLES / "slo_catalog.yaml")
    entries, _ = analyze(slos, EXAMPLES / "sli")
    by_service = {e.slo.service: e for e in entries}

    assert by_service["checkout-service"].status.severity == "critical"
    assert by_service["recommendation-engine"].status.severity == "warning"
    assert by_service["user-profile-service"].status.severity == "ok"


def test_critical_service_has_already_exhausted_budget():
    slos = load_catalog(EXAMPLES / "slo_catalog.yaml")
    entries, _ = analyze(slos, EXAMPLES / "sli")
    by_service = {e.slo.service: e for e in entries}

    assert by_service["checkout-service"].status.consumed_fraction >= 1.0
    assert by_service["checkout-service"].status.hours_to_exhaustion == 0.0


def test_warning_service_still_has_budget_left_but_is_burning_fast():
    slos = load_catalog(EXAMPLES / "slo_catalog.yaml")
    entries, _ = analyze(slos, EXAMPLES / "sli")
    by_service = {e.slo.service: e for e in entries}

    status = by_service["recommendation-engine"].status
    assert status.consumed_fraction < 1.0
    assert status.long_burn_rate >= 6.0


def test_entries_sorted_by_urgency_critical_first():
    slos = load_catalog(EXAMPLES / "slo_catalog.yaml")
    entries, _ = analyze(slos, EXAMPLES / "sli")

    assert entries[0].status.severity == "critical"
    assert entries[-1].status.severity == "ok"


def test_as_of_defaults_to_latest_sample_across_all_files():
    slos = load_catalog(EXAMPLES / "slo_catalog.yaml")
    _, evaluated_at = analyze(slos, EXAMPLES / "sli")
    assert evaluated_at.isoformat() == "2026-03-03T23:00:00+00:00"
