from __future__ import annotations

import csv
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path


@dataclass
class SLIPoint:
    timestamp: datetime
    total_requests: int
    bad_requests: int


def _parse_ts(value: str) -> datetime:
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def load_sli_history(path: str | Path) -> list[SLIPoint]:
    """Read an hourly 'timestamp,total_requests,bad_requests' CSV into sorted SLIPoints."""
    points = []
    with Path(path).open(newline="") as f:
        for row in csv.DictReader(f):
            points.append(
                SLIPoint(
                    timestamp=_parse_ts(row["timestamp"]),
                    total_requests=int(row["total_requests"]),
                    bad_requests=int(row["bad_requests"]),
                )
            )
    return sorted(points, key=lambda p: p.timestamp)
