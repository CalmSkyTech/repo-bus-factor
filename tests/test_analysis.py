from repo_bus_factor.analysis import aggregate, repo_bus_factor, review_bottlenecks, vacation_test
from repo_bus_factor.git_log import FileChange


def make_change(author: str, path: str, added: int, deleted: int = 0) -> FileChange:
    return FileChange(
        commit="abc123", author=author, date="2026-01-01", path=path, added=added, deleted=deleted
    )


def test_aggregate_by_file_splits_authors():
    changes = [
        make_change("Alice", "a.py", 80),
        make_change("Bob", "a.py", 20),
        make_change("Alice", "b.py", 10),
    ]
    scopes = aggregate(changes, by="file")
    assert scopes["a.py"].total_lines == 100
    assert scopes["a.py"].top_author == ("Alice", 0.8)
    assert scopes["b.py"].top_author == ("Alice", 1.0)


def test_aggregate_by_dir_groups_files():
    changes = [
        make_change("Alice", "src/a.py", 50),
        make_change("Bob", "src/b.py", 50),
    ]
    scopes = aggregate(changes, by="dir")
    assert set(scopes.keys()) == {"src"}
    assert scopes["src"].total_lines == 100


def test_bus_factor_single_owner_is_one():
    changes = [make_change("Alice", "a.py", 100)]
    scopes = aggregate(changes, by="file")
    assert scopes["a.py"].bus_factor(0.5) == 1


def test_bus_factor_even_split_needs_two_for_majority():
    changes = [make_change("Alice", "a.py", 50), make_change("Bob", "a.py", 50)]
    scopes = aggregate(changes, by="file")
    assert scopes["a.py"].bus_factor(0.5) == 1  # 50% share already meets a 0.5 threshold
    assert scopes["a.py"].bus_factor(0.51) == 2


def test_vacation_test_filters_by_threshold():
    changes = [
        make_change("Alice", "risky.py", 90),
        make_change("Bob", "risky.py", 10),
        make_change("Alice", "shared.py", 50),
        make_change("Bob", "shared.py", 50),
    ]
    scopes = aggregate(changes, by="file")
    at_risk = vacation_test(scopes, risk_threshold=0.8)
    assert [s.scope for s in at_risk] == ["risky.py"]


def test_review_bottlenecks_ranks_authors_by_at_risk_scope_count():
    changes = [
        make_change("Alice", "a.py", 90),
        make_change("Bob", "a.py", 10),
        make_change("Alice", "b.py", 90),
        make_change("Bob", "b.py", 10),
        make_change("Bob", "c.py", 100),
    ]
    scopes = aggregate(changes, by="file")
    bottlenecks = review_bottlenecks(scopes, risk_threshold=0.8)

    assert [b.author for b in bottlenecks] == ["Alice", "Bob"]
    assert bottlenecks[0].scope_count == 2
    assert set(bottlenecks[0].scopes) == {"a.py", "b.py"}
    assert bottlenecks[1].scope_count == 1
    assert bottlenecks[1].scopes == ["c.py"]


def test_review_bottlenecks_empty_when_no_scope_at_risk():
    changes = [make_change("Alice", "shared.py", 50), make_change("Bob", "shared.py", 50)]
    scopes = aggregate(changes, by="file")
    assert review_bottlenecks(scopes, risk_threshold=0.8) == []


def test_repo_bus_factor_aggregates_across_scopes():
    changes = [
        make_change("Alice", "a.py", 100),
        make_change("Alice", "b.py", 100),
        make_change("Bob", "c.py", 100),
    ]
    scopes = aggregate(changes, by="file")
    # Alice: 200/300 = 67%, already covers a 50% threshold alone
    assert repo_bus_factor(scopes, coverage=0.5) == 1
    assert repo_bus_factor(scopes, coverage=0.9) == 2
