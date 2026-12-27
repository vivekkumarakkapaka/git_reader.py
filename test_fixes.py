"""Regression tests for bugs found during review."""

from __future__ import annotations

import subprocess
from pathlib import Path

from git_changelog_gen.services.commit_gen import generate_commit_heuristic
from git_changelog_gen.services.git_reader import get_diff_summary, parse_unified_diff


def _repo(path: Path) -> Path:
    for cmd in (
        ["git", "init", "-q", "-b", "main"],
        ["git", "config", "user.name", "T"],
        ["git", "config", "user.email", "t@example.com"],
    ):
        subprocess.run(cmd, cwd=path, check=True, capture_output=True)
    (path / "a.txt").write_text("hi\n")
    subprocess.run(["git", "add", "."], cwd=path, check=True, capture_output=True)
    subprocess.run(["git", "commit", "-qm", "init"], cwd=path, check=True, capture_output=True)
    return path


def test_all_mode_includes_new_untracked_files(tmp_path: Path) -> None:
    repo = _repo(tmp_path)
    (repo / "newmod.py").write_text("def hello():\n    return 1\n")
    summary = get_diff_summary(staged=False, repo_path=repo)
    assert summary.file_paths == ["newmod.py"]
    assert summary.files[0].status == "added"
    assert "def hello" in summary.symbol_hints


def test_unicode_and_space_paths_are_not_escaped(tmp_path: Path) -> None:
    repo = _repo(tmp_path)
    (repo / "my file \u00e9.py").write_text("x = 1\n", encoding="utf-8")
    subprocess.run(["git", "add", "."], cwd=repo, check=True, capture_output=True)
    summary = get_diff_summary(staged=True, repo_path=repo)
    assert summary.file_paths == ["my file \u00e9.py"]
    assert summary.total_added == 1


def test_keywords_match_whole_words_only() -> None:
    diff = (
        "diff --git a/src/a.py b/src/a.py\n--- a/src/a.py\n+++ b/src/a.py\n"
        "@@ -1 +1,2 @@\n x = 1\n+y = 2  # nonetheless the prefix is fine\n"
    )
    assert generate_commit_heuristic(parse_unified_diff(diff)).commit_type != "fix"
