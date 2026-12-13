"""Knowledge-concentration, bus-factor, and vacation-test calculations."""

from __future__ import annotations

import posixpath
from collections import defaultdict
from dataclasses import dataclass, field

from repo_bus_factor.git_log import FileChange


def _scope_key(path: str, by: str) -> str:
    if by == "file":
        return path
    if by == "dir":
        d = posixpath.dirname(path)
        return d if d else "."
    raise ValueError(f"unknown scope: {by}")


@dataclass
class ScopeStats:
    scope: str
    total_lines: int
    author_lines: dict[str, int] = field(default_factory=dict)

    @property
    def authors_by_share(self) -> list[tuple[str, float]]:
        if self.total_lines == 0:
            return []
        ranked = sorted(self.author_lines.items(), key=lambda kv: kv[1], reverse=True)
        return [(author, lines / self.total_lines) for author, lines in ranked]

    @property
    def top_author(self) -> tuple[str, float] | None:
        shares = self.authors_by_share
        return shares[0] if shares else None

    def bus_factor(self, coverage: float = 0.5) -> int:
        """Minimum number of top authors whose combined share meets `coverage`."""
        cumulative = 0.0
        count = 0
        for _author, share in self.authors_by_share:
            cumulative += share
            count += 1
            if cumulative >= coverage:
                break
        return count


def aggregate(changes: list[FileChange], by: str = "file") -> dict[str, ScopeStats]:
    """Aggregate line changes into per-scope, per-author totals."""
    totals: dict[str, ScopeStats] = {}
    per_scope_author: dict[str, dict[str, int]] = defaultdict(lambda: defaultdict(int))

    for change in changes:
        key = _scope_key(change.path, by)
        per_scope_author[key][change.author] += change.lines_changed

    for key, author_lines in per_scope_author.items():
        totals[key] = ScopeStats(
            scope=key,
            total_lines=sum(author_lines.values()),
            author_lines=dict(author_lines),
        )
    return totals


def vacation_test(scopes: dict[str, ScopeStats], risk_threshold: float = 0.8) -> list[ScopeStats]:
    """Scopes where a single author owns >= risk_threshold of the knowledge."""
    at_risk = [s for s in scopes.values() if s.top_author and s.top_author[1] >= risk_threshold]
    return sorted(at_risk, key=lambda s: s.top_author[1], reverse=True)


@dataclass
class ReviewBottleneck:
    """An author who is the sole effective owner of many at-risk scopes.

    Vacation-test results are per-scope; this rolls them up per-author to
    surface the person questions and reviews route to across the whole
    repo — the "whose review is everyone waiting on" signal.
    """

    author: str
    scopes: list[str]

    @property
    def scope_count(self) -> int:
        return len(self.scopes)


def review_bottlenecks(scopes: dict[str, ScopeStats], risk_threshold: float = 0.8) -> list[ReviewBottleneck]:
    """Rank authors by how many at-risk scopes (see `vacation_test`) they own.

    An author who single-handedly owns many scopes is a review bottleneck
    even if no single scope looks alarming on its own.
    """
    owned: dict[str, list[str]] = defaultdict(list)
    for stats in vacation_test(scopes, risk_threshold=risk_threshold):
        author, _share = stats.top_author
        owned[author].append(stats.scope)

    bottlenecks = [ReviewBottleneck(author=author, scopes=scope_list) for author, scope_list in owned.items()]
    bottlenecks.sort(key=lambda b: b.scope_count, reverse=True)
    return bottlenecks


def repo_bus_factor(scopes: dict[str, ScopeStats], coverage: float = 0.5) -> int:
    """Repo-wide bus factor: min authors whose combined share covers `coverage`
    of all tracked lines across every scope."""
    author_totals: dict[str, int] = defaultdict(int)
    for stats in scopes.values():
        for author, lines in stats.author_lines.items():
            author_totals[author] += lines

    total = sum(author_totals.values())
    if total == 0:
        return 0

    ranked = sorted(author_totals.items(), key=lambda kv: kv[1], reverse=True)
    cumulative = 0
    count = 0
    for _author, lines in ranked:
        cumulative += lines
        count += 1
        if cumulative / total >= coverage:
            break
    return count
