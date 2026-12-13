"""Parse `git log --numstat` into per-file, per-author change records."""

from __future__ import annotations

import re
import subprocess
from dataclasses import dataclass

_FIELD_SEP = "\x1f"
_HEADER_PREFIX = "COMMIT" + _FIELD_SEP

# Rename entries in --numstat output take one of two forms:
#   "src/{old.py => new.py}"   (common prefix/suffix factored out)
#   "old/path.py => new/path.py"   (no common prefix, full paths on both sides)
_BRACE_RENAME_RE = re.compile(r"^(?P<prefix>.*)\{(?P<old>.*) => (?P<new>.*)\}(?P<suffix>.*)$")


@dataclass(frozen=True)
class FileChange:
    commit: str
    author: str
    date: str
    path: str
    added: int
    deleted: int

    @property
    def lines_changed(self) -> int:
        return self.added + self.deleted


def _expand_rename(path_field: str) -> tuple[str, str] | None:
    """Return (old_path, new_path) if `path_field` describes a rename, else None."""
    match = _BRACE_RENAME_RE.match(path_field)
    if match:
        prefix, old, new, suffix = match.group("prefix", "old", "new", "suffix")
        return prefix + old + suffix, prefix + new + suffix
    if " => " in path_field:
        old, new = path_field.split(" => ", 1)
        return old, new
    return None


def _run_git_log(repo_path: str, since: str | None, until: str | None) -> str:
    cmd = [
        "git",
        "-C",
        repo_path,
        "log",
        "--find-renames",
        "--pretty=format:" + _HEADER_PREFIX + "%H" + _FIELD_SEP + "%an" + _FIELD_SEP + "%ad",
        "--date=short",
        "--numstat",
    ]
    if since:
        cmd.append(f"--since={since}")
    if until:
        cmd.append(f"--until={until}")
    result = subprocess.run(cmd, capture_output=True, text=True, check=True)
    return result.stdout


def parse_log(repo_path: str, since: str | None = None, until: str | None = None) -> list[FileChange]:
    """Parse git log --numstat output for repo_path into FileChange records.

    Binary files (numstat reports "-\t-\tpath") are skipped — they carry no
    meaningful line-level knowledge signal.

    Renamed files are folded into their current path: git log emits commits
    newest-first, so by the time an older commit references a file's former
    name, the rename that retired that name has already been seen and
    recorded in `alias`. Every change made under an old name is attributed
    to whatever that name was most recently renamed to, so a file's full
    knowledge history survives its renames instead of splitting across
    each name it has ever had.
    """
    raw = _run_git_log(repo_path, since, until)
    changes: list[FileChange] = []
    commit = author = date = None
    alias: dict[str, str] = {}

    def resolve(path: str) -> str:
        seen = set()
        while path in alias and path not in seen:
            seen.add(path)
            path = alias[path]
        return path

    for line in raw.splitlines():
        if not line:
            continue
        if line.startswith(_HEADER_PREFIX):
            _, commit, author, date = line.split(_FIELD_SEP)
            continue
        parts = line.split("\t", 2)
        if len(parts) != 3 or commit is None:
            continue
        added_s, deleted_s, path_field = parts
        if added_s == "-" or deleted_s == "-":
            continue  # binary file

        rename = _expand_rename(path_field)
        if rename:
            old_path, new_path = rename
            canonical = resolve(new_path)
            alias[old_path] = canonical
            path = canonical
        else:
            path = resolve(path_field)

        changes.append(
            FileChange(
                commit=commit,
                author=author,
                date=date,
                path=path,
                added=int(added_s),
                deleted=int(deleted_s),
            )
        )
    return changes
