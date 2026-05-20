"""
pitviper.data.git.repository
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
Git integration layer using GitPython.
Provides a clean interface to Git operations without leaking GitPython
types into the domain layer.
"""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Any

from pitviper.core.models import FileStatus

log = logging.getLogger(__name__)


def _git_available() -> bool:
    try:
        import git  # noqa: F401
        return True
    except ImportError:
        return False


class GitRepository:
    """
    Wraps a Git repository for PitViper.

    All methods return plain Python types — no GitPython objects leak out.
    Handles the case where GitPython is not installed (graceful no-op).
    """

    def __init__(self, path: Path) -> None:
        self._path = path
        self._repo: Any = None
        self._available = _git_available()
        if self._available:
            self._try_open()

    def _try_open(self) -> None:
        try:
            import git
            self._repo = git.Repo(self._path, search_parent_directories=True)
        except Exception:
            self._repo = None

    # ------------------------------------------------------------------
    # Status
    # ------------------------------------------------------------------

    @property
    def is_valid(self) -> bool:
        return self._repo is not None

    def root(self) -> Path | None:
        if self._repo is None:
            return None
        return Path(self._repo.working_tree_dir)

    def current_branch(self) -> str:
        if self._repo is None:
            return ""
        try:
            return self._repo.active_branch.name
        except TypeError:
            # Detached HEAD
            return self._repo.head.commit.hexsha[:8]

    def file_statuses(self) -> dict[Path, FileStatus]:
        """Return a mapping of file paths to their Git status."""
        if self._repo is None:
            return {}
        result: dict[Path, FileStatus] = {}
        try:
            # Staged changes
            for diff in self._repo.index.diff("HEAD"):
                p = Path(self._repo.working_tree_dir) / diff.a_path
                result[p] = FileStatus.STAGED

            # Unstaged changes (modified, deleted)
            for diff in self._repo.index.diff(None):
                p = Path(self._repo.working_tree_dir) / diff.a_path
                if diff.deleted_file:
                    result[p] = FileStatus.DELETED
                elif p in result:
                    result[p] = FileStatus.STAGED_MODIFIED
                else:
                    result[p] = FileStatus.MODIFIED

            # Untracked
            for uf in self._repo.untracked_files:
                p = Path(self._repo.working_tree_dir) / uf
                result[p] = FileStatus.UNTRACKED

        except Exception as exc:
            log.debug("Git status error: %s", exc)

        return result

    def file_status(self, path: Path) -> FileStatus:
        statuses = self.file_statuses()
        return statuses.get(path, FileStatus.CLEAN)

    # ------------------------------------------------------------------
    # Staging & commits
    # ------------------------------------------------------------------

    def stage(self, paths: list[Path]) -> bool:
        if self._repo is None:
            return False
        try:
            self._repo.index.add([str(p) for p in paths])
            return True
        except Exception as exc:
            log.error("Git stage failed: %s", exc)
            return False

    def unstage(self, paths: list[Path]) -> bool:
        if self._repo is None:
            return False
        try:
            self._repo.index.reset(paths=[str(p) for p in paths])
            return True
        except Exception as exc:
            log.error("Git unstage failed: %s", exc)
            return False

    def commit(self, message: str, author_name: str = "", author_email: str = "") -> bool:
        if self._repo is None:
            return False
        try:
            kwargs: dict[str, Any] = {}
            if author_name and author_email:
                import git
                kwargs["author"] = git.Actor(author_name, author_email)
            self._repo.index.commit(message, **kwargs)
            return True
        except Exception as exc:
            log.error("Git commit failed: %s", exc)
            return False

    def discard_changes(self, path: Path) -> bool:
        if self._repo is None:
            return False
        try:
            self._repo.git.checkout("--", str(path))
            return True
        except Exception as exc:
            log.error("Git discard failed: %s", exc)
            return False

    # ------------------------------------------------------------------
    # Branch operations
    # ------------------------------------------------------------------

    def branches(self) -> list[str]:
        if self._repo is None:
            return []
        try:
            return [b.name for b in self._repo.branches]
        except Exception:
            return []

    def remote_branches(self) -> list[str]:
        if self._repo is None:
            return []
        try:
            return [r.name for r in self._repo.remote().refs]
        except Exception:
            return []

    def create_branch(self, name: str, checkout: bool = True) -> bool:
        if self._repo is None:
            return False
        try:
            branch = self._repo.create_head(name)
            if checkout:
                branch.checkout()
            return True
        except Exception as exc:
            log.error("Git create branch failed: %s", exc)
            return False

    def checkout(self, branch: str) -> bool:
        if self._repo is None:
            return False
        try:
            self._repo.git.checkout(branch)
            return True
        except Exception as exc:
            log.error("Git checkout failed: %s", exc)
            return False

    # ------------------------------------------------------------------
    # Remotes
    # ------------------------------------------------------------------

    def fetch(self, remote: str = "origin") -> bool:
        if self._repo is None:
            return False
        try:
            self._repo.remote(remote).fetch()
            return True
        except Exception as exc:
            log.error("Git fetch failed: %s", exc)
            return False

    def pull(self, remote: str = "origin", branch: str = "") -> bool:
        if self._repo is None:
            return False
        try:
            args = [remote]
            if branch:
                args.append(branch)
            self._repo.remote(remote).pull()
            return True
        except Exception as exc:
            log.error("Git pull failed: %s", exc)
            return False

    def push(self, remote: str = "origin", branch: str = "") -> bool:
        if self._repo is None:
            return False
        try:
            args = [remote]
            if branch:
                args.append(f"refs/heads/{branch}")
            self._repo.remote(remote).push()
            return True
        except Exception as exc:
            log.error("Git push failed: %s", exc)
            return False

    # ------------------------------------------------------------------
    # Log
    # ------------------------------------------------------------------

    def log(self, max_count: int = 50) -> list[dict[str, str]]:
        if self._repo is None:
            return []
        try:
            commits = []
            for c in self._repo.iter_commits(max_count=max_count):
                commits.append({
                    "hash": c.hexsha,
                    "short_hash": c.hexsha[:8],
                    "message": c.message.strip(),
                    "author": f"{c.author.name} <{c.author.email}>",
                    "date": c.committed_datetime.isoformat(),
                })
            return commits
        except Exception as exc:
            log.error("Git log failed: %s", exc)
            return []

    # ------------------------------------------------------------------
    # Diff
    # ------------------------------------------------------------------

    def diff(self, path: Path | None = None) -> str:
        if self._repo is None:
            return ""
        try:
            if path:
                return self._repo.git.diff(str(path))
            return self._repo.git.diff()
        except Exception as exc:
            log.error("Git diff failed: %s", exc)
            return ""

    def blame(self, path: Path) -> list[dict[str, str]]:
        """Return per-line blame info for a file."""
        if self._repo is None:
            return []
        try:
            blame_data = self._repo.blame("HEAD", str(path))
            result = []
            for commit, lines in blame_data:
                for _ in lines:
                    result.append({
                        "hash": commit.hexsha[:8],
                        "author": commit.author.name,
                        "date": commit.committed_datetime.strftime("%Y-%m-%d"),
                        "message": commit.message.split("\n")[0],
                    })
            return result
        except Exception as exc:
            log.error("Git blame failed: %s", exc)
            return []
