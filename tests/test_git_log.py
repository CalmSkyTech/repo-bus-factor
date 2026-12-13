import subprocess
from pathlib import Path

from repo_bus_factor.git_log import parse_log


def _git(repo: Path, *args: str) -> None:
    subprocess.run(["git", "-C", str(repo), *args], check=True, capture_output=True, text=True)


def _init_repo(repo: Path) -> None:
    repo.mkdir()
    _git(repo, "init", "-q")
    _git(repo, "config", "user.email", "test@example.com")
    _git(repo, "config", "user.name", "Test User")


def test_rename_folds_history_into_current_path(tmp_path: Path) -> None:
    repo = tmp_path / "repo"
    _init_repo(repo)

    old = repo / "old_name.py"
    old.write_text("line1\nline2\nline3\nline4\nline5\n")
    _git(repo, "add", "old_name.py")
    _git(repo, "commit", "-q", "-m", "add old_name.py")

    _git(repo, "mv", "old_name.py", "new_name.py")
    _git(repo, "commit", "-q", "-m", "rename to new_name.py")

    changes = parse_log(str(repo))
    paths = {c.path for c in changes}

    assert paths == {"new_name.py"}
    assert sum(c.lines_changed for c in changes if c.path == "new_name.py") == 5


def test_rename_with_common_prefix_folds_into_current_path(tmp_path: Path) -> None:
    repo = tmp_path / "repo"
    _init_repo(repo)
    (repo / "src").mkdir()

    old = repo / "src" / "old.py"
    old.write_text("a\nb\n")
    _git(repo, "add", "src/old.py")
    _git(repo, "commit", "-q", "-m", "add src/old.py")

    _git(repo, "mv", "src/old.py", "src/new.py")
    _git(repo, "commit", "-q", "-m", "rename within src/")

    changes = parse_log(str(repo))
    paths = {c.path for c in changes}

    assert paths == {"src/new.py"}


def test_double_rename_folds_all_history_into_final_path(tmp_path: Path) -> None:
    repo = tmp_path / "repo"
    _init_repo(repo)

    a = repo / "a.py"
    a.write_text("x\ny\ny\n")
    _git(repo, "add", "a.py")
    _git(repo, "commit", "-q", "-m", "add a.py")

    _git(repo, "mv", "a.py", "b.py")
    _git(repo, "commit", "-q", "-m", "rename a -> b")

    _git(repo, "mv", "b.py", "c.py")
    _git(repo, "commit", "-q", "-m", "rename b -> c")

    changes = parse_log(str(repo))
    paths = {c.path for c in changes}

    assert paths == {"c.py"}
