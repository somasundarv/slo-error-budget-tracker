from __future__ import annotations

from datetime import datetime

from rich.console import Console
from rich.table import Table

from .analyzer import BudgetEntry

_STYLE = {"critical": "red", "warning": "yellow", "ok": "green", "unknown": "white"}


def render_table(entries: list[BudgetEntry], evaluated_at: datetime) -> None:
    table = Table(title=f"Error Budget Report (as of {evaluated_at.isoformat()})")
    table.add_column("Service")
    table.add_column("SLO")
    table.add_column("Window")
    table.add_column("Budget consumed")
    table.add_column("Burn (short)")
    table.add_column("Burn (long)")
    table.add_column("Severity")
    table.add_column("Hours to exhaustion")

    for e in entries:
        s = e.status
        style = _STYLE.get(s.severity, "white")
        table.add_row(
            e.slo.service,
            f"{e.slo.slo_target_percent:.2f}%",
            f"{e.slo.window_days}d",
            f"{s.consumed_fraction * 100:.1f}%",
            f"{s.short_burn_rate:.1f}x",
            f"{s.long_burn_rate:.1f}x",
            f"[{style}]{s.severity}[/{style}]",
            str(s.hours_to_exhaustion) if s.hours_to_exhaustion is not None else "-",
        )
    Console().print(table)


def render_markdown(entries: list[BudgetEntry], evaluated_at: datetime) -> str:
    lines = [
        f"_Evaluated as of {evaluated_at.isoformat()}_",
        "",
        "| Service | SLO | Window | Budget consumed | Burn (short) | Burn (long) | Severity | Hours to exhaustion |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for e in entries:
        s = e.status
        lines.append(
            f"| {e.slo.service} | {e.slo.slo_target_percent:.2f}% | {e.slo.window_days}d "
            f"| {s.consumed_fraction * 100:.1f}% | {s.short_burn_rate:.1f}x | {s.long_burn_rate:.1f}x "
            f"| {s.severity} | {s.hours_to_exhaustion if s.hours_to_exhaustion is not None else '-'} |"
        )
    return "\n".join(lines)
