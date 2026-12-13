from __future__ import annotations

import posixpath
from enum import Enum
from pathlib import Path

import typer

from repo_bus_factor.analysis import aggregate, repo_bus_factor, review_bottlenecks, vacation_test
from repo_bus_factor.git_log import parse_log
from repo_bus_factor.report import (
    render_html,
    render_markdown,
    render_review_bottlenecks,
    render_summary,
    render_top_concentration,
    render_vacation_test,
)

app = typer.Typer(add_completion=False, help="Knowledge-silo analyzer for git repositories.")


class OutputFormat(str, Enum):
    table = "table"
    markdown = "markdown"
    html = "html"


@app.command()
def analyze(
    path: str = typer.Argument(".", help="Path to a local git repository."),
    by: str = typer.Option("file", "--by", help="Aggregation scope: 'file' or 'dir'."),
    coverage: float = typer.Option(0.5, "--coverage", help="Bus-factor coverage threshold (0-1)."),
    risk_threshold: float = typer.Option(
        0.8, "--risk-threshold", help="Single-owner share that counts as vacation-test risk (0-1)."
    ),
    since: str | None = typer.Option(None, "--since", help="Only consider commits after this date."),
    until: str | None = typer.Option(None, "--until", help="Only consider commits before this date."),
    limit: int = typer.Option(15, "--limit", help="Max rows to show per table."),
    format: OutputFormat = typer.Option(
        OutputFormat.table, "--format", help="Output format: 'table' (terminal), 'markdown', or 'html'."
    ),
    output: Path | None = typer.Option(
        None, "--output", help="Write markdown/html output to this file instead of stdout."
    ),
) -> None:
    """Analyze git history for knowledge concentration, bus factor, and vacation-test risk."""
    changes = parse_log(path, since=since, until=until)
    if not changes:
        typer.echo("No non-binary file changes found for the given range.")
        raise typer.Exit(code=1)

    scopes = aggregate(changes, by=by)
    overall_bf = repo_bus_factor(scopes, coverage=coverage)
    repo_name = posixpath.basename(posixpath.abspath(path).rstrip("/"))
    at_risk = vacation_test(scopes, risk_threshold=risk_threshold)
    bottlenecks = review_bottlenecks(scopes, risk_threshold=risk_threshold)

    if format is OutputFormat.table:
        render_summary(repo_name, len(scopes), overall_bf, coverage)
        render_top_concentration(scopes, by=by, limit=limit)
        render_vacation_test(at_risk, by=by, limit=limit)
        render_review_bottlenecks(bottlenecks, limit=limit)
        return

    renderer = render_markdown if format is OutputFormat.markdown else render_html
    rendered = renderer(
        repo_name=repo_name,
        scope_count=len(scopes),
        overall_bus_factor=overall_bf,
        coverage=coverage,
        scopes=scopes,
        at_risk=at_risk,
        bottlenecks=bottlenecks,
        by=by,
        limit=limit,
    )
    if output:
        output.write_text(rendered)
        typer.echo(f"Wrote {format.value} report to {output}")
    else:
        typer.echo(rendered)


if __name__ == "__main__":
    app()
