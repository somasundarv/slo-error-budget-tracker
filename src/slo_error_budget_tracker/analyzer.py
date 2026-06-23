from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from .budget import BudgetStatus, compute_budget_status
from .catalog import CRITICALITY_WEIGHT, SLO
from .sli import load_sli_history

_SEVERITY_RANK = {"critical": 3, "warning": 2, "ok": 1, "unknown": 0}


@dataclass
class BudgetEntry:
    slo: SLO
    status: BudgetStatus

    @property
    def urgency_score(self) -> float:
        weight = CRITICALITY_WEIGHT.get(self.slo.criticality, 1)
        return round(weight * _SEVERITY_RANK.get(self.status.severity, 0), 1)


def analyze(
    slos: list[SLO],
    sli_dir: str | Path,
    as_of: datetime | None = None,
    short_window_hours: float = 1.0,
    long_window_hours: float = 6.0,
) -> tuple[list[BudgetEntry], datetime]:
    sli_dir = Path(sli_dir)
    points_by_service = {slo.service: load_sli_history(sli_dir / slo.sli_file) for slo in slos}

    if as_of is None:
        as_of = max(p.timestamp for points in points_by_service.values() for p in points)

    entries = [
        BudgetEntry(slo=slo, status=compute_budget_status(slo, points_by_service[slo.service], as_of, short_window_hours, long_window_hours))
        for slo in slos
    ]
    entries.sort(key=lambda e: (e.urgency_score, e.status.consumed_fraction), reverse=True)
    return entries, as_of
