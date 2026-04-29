"""Git tools — real git operations via subprocess.

Operates on the current working directory or a specified repo path.
"""

from __future__ import annotations

import subprocess
from pathlib import Path

from langchain_core.tools import tool

from nayan.observability.logging import get_logger

log = get_logger(__name__)


def _git(args: list[str], cwd: str | None = None) -> str:
    """Run a git command and return output."""
    try:
        result = subprocess.run(
            ["git"] + args,
            capture_output=True,
            text=True,
            timeout=30,
            cwd=cwd or str(Path.cwd()),
        )
        output = result.stdout or result.stderr or ""
        if result.returncode != 0 and result.stderr:
            return f"❌ git error: {result.stderr.strip()}"
        return output.strip() if output.strip() else "(no output)"
    except FileNotFoundError:
        return "❌ Git is not installed or not in PATH."
    except subprocess.TimeoutExpired:
        return "⏱️ Git command timed out."
    except Exception as e:
        return f"❌ Error: {e}"


@tool
def git_status(repo_path: str = "") -> str:
    """Get the current git status (modified, staged, untracked files).

    Args:
        repo_path: Optional path to the repository. Defaults to current directory.
    """
    return _git(["status", "--short", "--branch"], cwd=repo_path or None)


@tool
def git_log(count: int = 10, repo_path: str = "") -> str:
    """Show recent git commits.

    Args:
        count: Number of commits to show (default 10, max 50).
        repo_path: Optional path to the repository.
    """
    count = min(count, 50)
    return _git(
        ["log", f"-{count}", "--oneline", "--decorate", "--graph"],
        cwd=repo_path or None,
    )


@tool
def git_diff(staged: bool = False, repo_path: str = "") -> str:
    """Show git diff (unstaged changes by default).

    Args:
        staged: If True, show staged changes instead.
        repo_path: Optional path to the repository.
    """
    args = ["diff", "--stat"]
    if staged:
        args.append("--cached")
    result = _git(args, cwd=repo_path or None)

    # Also get a brief content diff (limited)
    detail_args = ["diff"]
    if staged:
        detail_args.append("--cached")
    detail = _git(detail_args, cwd=repo_path or None)

    if len(detail) > 3000:
        detail = detail[:3000] + "\n\n... (diff truncated)"

    return f"{result}\n\n{detail}"


@tool
def git_commit(message: str, repo_path: str = "") -> str:
    """Stage all changes and commit with the given message.

    Args:
        message: Commit message.
        repo_path: Optional path to the repository.
    """
    if not message.strip():
        return "❌ Commit message cannot be empty."

    # Stage all changes first
    stage_result = _git(["add", "-A"], cwd=repo_path or None)
    if stage_result.startswith("❌"):
        return stage_result

    # Commit
    result = _git(["commit", "-m", message], cwd=repo_path or None)
    log.info("git_commit", message=message[:50])
    return result


TOOLS = [git_status, git_log, git_diff, git_commit]
