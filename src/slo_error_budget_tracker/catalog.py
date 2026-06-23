from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import yaml

CRITICALITY_WEIGHT = {"tier1": 3, "tier2": 2, "tier3": 1}


@dataclass
class SLO:
    service: str
    owner: str
    criticality: str
    slo_target_percent: float
    window_days: int
    sli_file: str


def load_catalog(path: str | Path) -> list[SLO]:
    data = yaml.safe_load(Path(path).read_text())
    return [
        SLO(
            service=e["service"],
            owner=e.get("owner", "unknown"),
            criticality=e.get("criticality", "tier3"),
            slo_target_percent=float(e["slo_target_percent"]),
            window_days=int(e.get("window_days", 30)),
            sli_file=e["sli_file"],
        )
        for e in data["slos"]
    ]
