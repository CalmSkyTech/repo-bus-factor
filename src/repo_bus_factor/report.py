"""Screenshot-friendly terminal output via rich, plus markdown/HTML export
for sharing results outside a terminal (READMEs, launch posts, issues)."""

from __future__ import annotations

import io

from rich.console import Console
from rich.panel import Panel
from rich.table import Table

from repo_bus_factor.analysis import ReviewBottleneck, ScopeStats

console = Console()


def _risk_color(share: float) -> str:
    if share >= 0.8:
        return "red"
    if share >= 0.5:
        return "yellow"
    return "green"


def render_summary(
    repo_name: str, scope_count: int, overall_bus_factor: int, coverage: float, *, console: Console = console
) -> None:
    console.print(
        Panel(
            f"[bold]{scope_count}[/bold] files analyzed\n"
            f"[bold]Bus factor: {overall_bus_factor}[/bold] "
            f"(people needed to cover {coverage:.0%} of all changed lines)",
            title=f"repo-bus-factor — {repo_name}",
            border_style="cyan",
        )
    )


def render_vacation_test(
    at_risk: list[ScopeStats], by: str, limit: int, *, console: Console = console
) -> None:
    table = Table(title=f"Vacation Test — single-owner {by}s at risk", show_lines=False)
    table.add_column(by.capitalize(), overflow="fold")
    table.add_column("Owner", style="bold")
    table.add_column("Concentration", justify="right")
    table.add_column("Lines", justify="right")

    for stats in at_risk[:limit]:
        author, share = stats.top_author
        table.add_row(
            stats.scope,
            author,
            f"[{_risk_color(share)}]{share:.0%}[/{_risk_color(share)}]",
            str(stats.total_lines),
        )

    if not at_risk:
        console.print("[green]No single-owner risk found at this threshold.[/green]")
        return
    console.print(table)


def render_top_concentration(
    scopes: dict[str, ScopeStats], by: str, limit: int, *, console: Console = console
) -> None:
    ranked = sorted(
        (s for s in scopes.values() if s.top_author),
        key=lambda s: s.top_author[1],
        reverse=True,
    )
    table = Table(title=f"Top {limit} {by}s by knowledge concentration")
    table.add_column(by.capitalize(), overflow="fold")
    table.add_column("Top author", style="bold")
    table.add_column("Share", justify="right")
    table.add_column("Bus factor (50%)", justify="right")

    for stats in ranked[:limit]:
        author, share = stats.top_author
        table.add_row(
            stats.scope,
            author,
            f"[{_risk_color(share)}]{share:.0%}[/{_risk_color(share)}]",
            str(stats.bus_factor(0.5)),
        )
    console.print(table)


def render_review_bottlenecks(
    bottlenecks: list[ReviewBottleneck], limit: int, *, console: Console = console
) -> None:
    if not bottlenecks:
        console.print("[green]No review bottlenecks found at this threshold.[/green]")
        return

    table = Table(title="Review Bottlenecks — who most at-risk scopes route through")
    table.add_column("Author", style="bold")
    table.add_column("At-risk scopes", justify="right")
    table.add_column("Sample scopes", overflow="fold")

    for b in bottlenecks[:limit]:
        table.add_row(b.author, str(b.scope_count), ", ".join(b.scopes[:3]))
    console.print(table)


def render_html(
    *,
    repo_name: str,
    scope_count: int,
    overall_bus_factor: int,
    coverage: float,
    scopes: dict[str, ScopeStats],
    at_risk: list[ScopeStats],
    bottlenecks: list[ReviewBottleneck],
    by: str,
    limit: int,
) -> str:
    """Render the same tables as the terminal report to a standalone HTML string."""
    buf = io.StringIO()
    export_console = Console(record=True, file=buf, width=100, force_terminal=True)
    render_summary(repo_name, scope_count, overall_bus_factor, coverage, console=export_console)
    render_top_concentration(scopes, by=by, limit=limit, console=export_console)
    render_vacation_test(at_risk, by=by, limit=limit, console=export_console)
    render_review_bottlenecks(bottlenecks, limit=limit, console=export_console)
    return export_console.export_html(inline_styles=True)


def render_markdown(
    *,
    repo_name: str,
    scope_count: int,
    overall_bus_factor: int,
    coverage: float,
    scopes: dict[str, ScopeStats],
    at_risk: list[ScopeStats],
    bottlenecks: list[ReviewBottleneck],
    by: str,
    limit: int,
) -> str:
    """Render the report as GitHub-flavored markdown, for READMEs, issues, and launch posts."""
    lines = [
        f"# repo-bus-factor — {repo_name}",
        "",
        f"**{scope_count}** {by}s analyzed — **Bus factor: {overall_bus_factor}** "
        f"(people needed to cover {coverage:.0%} of all changed lines)",
        "",
        f"## Top {limit} {by}s by knowledge concentration",
        "",
        f"| {by.capitalize()} | Top author | Share | Bus factor (50%) |",
        "|---|---|---|---|",
    ]
    ranked = sorted((s for s in scopes.values() if s.top_author), key=lambda s: s.top_author[1], reverse=True)
    for stats in ranked[:limit]:
        author, share = stats.top_author
        lines.append(f"| {stats.scope} | {author} | {share:.0%} | {stats.bus_factor(0.5)} |")

    lines += ["", f"## Vacation Test — single-owner {by}s at risk", ""]
    if not at_risk:
        lines.append("No single-owner risk found at this threshold.")
    else:
        lines += [f"| {by.capitalize()} | Owner | Concentration | Lines |", "|---|---|---|---|"]
        for stats in at_risk[:limit]:
            author, share = stats.top_author
            lines.append(f"| {stats.scope} | {author} | {share:.0%} | {stats.total_lines} |")

    lines += ["", "## Review Bottlenecks — who most at-risk scopes route through", ""]
    if not bottlenecks:
        lines.append("No review bottlenecks found at this threshold.")
    else:
        lines += ["| Author | At-risk scopes | Sample scopes |", "|---|---|---|"]
        for b in bottlenecks[:limit]:
            lines.append(f"| {b.author} | {b.scope_count} | {', '.join(b.scopes[:3])} |")

    return "\n".join(lines) + "\n"
