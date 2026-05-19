"""
Git integration (FR-105 to FR-125).
Local Git operations only - no cloud sync.
"""

from pathlib import Path
from typing import Optional, List, Tuple
from git import Actor, Repo, GitCommandError


class GitRepository:
    """Git repository management (FR-105 to FR-125)."""

    def __init__(self, repo_path: Path) -> None:
        """Initialize Git repository."""
        self.repo_path = Path(repo_path)

    def _open_repo(self) -> Optional[Repo]:
        try:
            return Repo(str(self.repo_path))
        except Exception:
            return None

    def is_git_repo(self) -> bool:
        """Check if directory is a Git repo."""
        repo = self._open_repo()
        if not repo:
            return False
        try:
            return True
        finally:
            repo.close()

    def init_repo(self) -> bool:
        """Initialize new Git repository."""
        try:
            repo = Repo.init(str(self.repo_path))
            repo.close()
            return True
        except Exception:
            return False

    def get_status(self) -> dict:
        """Get repository status (FR-105)."""
        repo = self._open_repo()
        if not repo:
            return {}

        try:
            status = {
                "modified": [],
                "staged": [],
                "untracked": [],
            }

            for item in repo.index.diff(None):
                status["modified"].append(item.a_path)

            for item in repo.index.diff("HEAD"):
                status["staged"].append(item.a_path)

            for file_path in repo.untracked_files:
                status["untracked"].append(file_path)

            return status
        except Exception:
            return {}
        finally:
            repo.close()

    def stage_file(self, file_path: Path) -> bool:
        """Stage file for commit (FR-106)."""
        repo = self._open_repo()
        if not repo:
            return False

        try:
            repo.index.add([str(file_path)])
            return True
        except Exception:
            return False
        finally:
            repo.close()

    def unstage_file(self, file_path: Path) -> bool:
        """Unstage file (FR-106)."""
        repo = self._open_repo()
        if not repo:
            return False

        try:
            repo.index.remove([str(file_path)])
            return True
        except Exception:
            return False
        finally:
            repo.close()

    def commit(
        self,
        message: str,
        author_name: str = "PitViper",
        author_email: str = "dev@pitviper.dev",
    ) -> bool:
        """Commit changes (FR-107)."""
        repo = self._open_repo()
        if not repo:
            return False

        try:
            author = Actor(author_name, author_email)
            repo.index.commit(message, author=author)
            return True
        except Exception:
            return False
        finally:
            repo.close()

    def get_diff(self, file_path: Path) -> str:
        """Get diff for file (FR-109)."""
        repo = self._open_repo()
        if not repo:
            return ""

        try:
            diff = repo.git.diff(str(file_path))
            return diff
        except Exception:
            return ""
        finally:
            repo.close()

    def get_branches(self) -> List[str]:
        """Get all branches (FR-110)."""
        repo = self._open_repo()
        if not repo:
            return []

        try:
            return [head.name for head in repo.heads]
        except Exception:
            return []
        finally:
            repo.close()

    def create_branch(self, branch_name: str) -> bool:
        """Create new branch (FR-110)."""
        repo = self._open_repo()
        if not repo:
            return False

        try:
            repo.create_head(branch_name)
            return True
        except Exception:
            return False
        finally:
            repo.close()

    def switch_branch(self, branch_name: str) -> bool:
        """Switch to branch (FR-110)."""
        repo = self._open_repo()
        if not repo:
            return False

        try:
            repo.heads[branch_name].checkout()
            return True
        except Exception:
            return False
        finally:
            repo.close()

    def get_log(self, max_count: int = 10) -> List[dict]:
        """Get commit log (FR-115)."""
        repo = self._open_repo()
        if not repo:
            return []

        try:
            commits = []
            for commit in repo.iter_commits(max_count=max_count):
                commits.append(
                    {
                        "hash": commit.hexsha[:7],
                        "message": commit.message.strip(),
                        "author": commit.author.name,
                        "date": commit.committed_datetime.isoformat(),
                    }
                )
            return commits
        except Exception:
            return []
        finally:
            repo.close()

    def get_blame(self, file_path: Path) -> List[Tuple[str, str]]:
        """Get blame info for file (FR-116)."""
        repo = self._open_repo()
        if not repo:
            return []

        try:
            blame = []
            for commit, lines in repo.blame("HEAD", str(file_path)):
                for line in lines:
                    blame.append((commit.hexsha[:7], line))
            return blame
        except Exception:
            return []
        finally:
            repo.close()

    def push(self, remote: str = "origin") -> bool:
        """Push to remote (FR-113)."""
        repo = self._open_repo()
        if not repo:
            return False

        try:
            repo.remotes[remote].push()
            return True
        except Exception:
            return False
        finally:
            repo.close()

    def pull(self, remote: str = "origin") -> bool:
        """Pull from remote (FR-113)."""
        repo = self._open_repo()
        if not repo:
            return False

        try:
            repo.remotes[remote].pull()
            return True
        except Exception:
            return False
        finally:
            repo.close()

    def create_tag(self, tag_name: str, message: str = "") -> bool:
        """Create tag (FR-117)."""
        repo = self._open_repo()
        if not repo:
            return False

        try:
            repo.create_tag(
                tag_name, ref="HEAD", message=message if message else tag_name
            )
            return True
        except Exception:
            return False
        finally:
            repo.close()
