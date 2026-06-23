from __future__ import annotations

from datetime import datetime
from pathlib import Path

import click

from .analyzer import analyze
from .catalog import load_catalog
from .report import render_markdown, render_table


def _parse_ts(value: str) -> datetime:
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


@click.command()
@click.option("--catalog", "catalog_path", required=True, type=click.Path(exists=True), help="SLO catalog YAML.")
@click.option(
    "--sli-dir", "sli_dir", required=True, type=click.Path(exists=True, file_okay=False), help="Directory of per-service SLI CSVs."
)
@click.option(
    "--as-of",
    "as_of_str",
    default=None,
    help="ISO timestamp to evaluate as 'now'. Defaults to the latest sample across all SLI files.",
)
@click.option("--short-window-hours", default=1.0, show_default=True, type=float)
@click.option("--long-window-hours", default=6.0, show_default=True, type=float)
@click.option("--format", "fmt", type=click.Choice(["table", "markdown"]), default="table")
@click.option("--output", "output_path", type=click.Path(), default=None, help="Write markdown report to a file.")
@click.option("--fail-on-critical", is_flag=True, help="Exit 1 if any service is at critical severity.")
def main(
    catalog_path: str,
    sli_dir: str,
    as_of_str: str | None,
    short_window_hours: float,
    long_window_hours: float,
    fmt: str,
    output_path: str | None,
    fail_on_critical: bool,
) -> None:
    """Compute SLO error-budget consumption and multi-window burn rate per service."""
    slos = load_catalog(catalog_path)
    as_of = _parse_ts(as_of_str) if as_of_str else None
    entries, evaluated_at = analyze(slos, sli_dir, as_of, short_window_hours, long_window_hours)

    if fmt == "table":
        render_table(entries, evaluated_at)
    else:
        markdown = render_markdown(entries, evaluated_at)
        if output_path:
            Path(output_path).write_text(markdown + "\n")
        else:
            click.echo(markdown)

    if fail_on_critical and any(e.status.severity == "critical" for e in entries):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
