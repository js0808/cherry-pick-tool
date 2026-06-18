import os
import subprocess
from dataclasses import dataclass
from typing import List, Optional, Tuple


@dataclass
class Commit:
    sha: str
    message: str

    def __str__(self):
        return f"{self.sha[:8]} {self.message}"


@dataclass
class GitResult:
    success: bool
    message: str
    has_conflict: bool = False
    conflict_files: List[str] = None

    def __post_init__(self):
        if self.conflict_files is None:
            self.conflict_files = []


class GitOps:
    def __init__(self, repo_path: str):
        self.repo_path = repo_path
        self._validate_repo()

    def _validate_repo(self):
        git_dir = os.path.join(self.repo_path, ".git")
        if not os.path.exists(git_dir):
            raise ValueError(f"Not a valid git repository: {self.repo_path}")

    def _run_git(
        self, *args, check: bool = False
    ) -> Tuple[bool, str, int]:
        try:
            result = subprocess.run(
                ["git"] + list(args),
                cwd=self.repo_path,
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
            )
            output = result.stdout + result.stderr
            return result.returncode == 0, output.strip(), result.returncode
        except Exception as e:
            return False, str(e), -1

    def get_current_branch(self) -> str:
        success, output, _ = self._run_git("branch", "--show-current")
        return output if success else ""

    def get_remote_branches(self) -> List[str]:
        success, output, _ = self._run_git("branch", "-r")
        if not success:
            return []
        branches = []
        for line in output.split("\n"):
            line = line.strip()
            if line and "HEAD" not in line and "->" not in line:
                if line.startswith("origin/"):
                    branch_name = line[7:]
                    if branch_name:
                        branches.append(branch_name)
        return sorted(branches)

    def get_local_branches(self) -> List[str]:
        success, output, _ = self._run_git("branch")
        if not success:
            return []
        branches = []
        for line in output.split("\n"):
            line = line.strip()
            if line:
                if line.startswith("* "):
                    branches.append(line[2:])
                else:
                    branches.append(line)
        return branches

    def get_commits(self, branch: str, count: int = 50) -> List[Commit]:
        success, output, _ = self._run_git(
            "log", branch, "--oneline", "-n", str(count), "--reverse"
        )
        if not success:
            return []
        commits = []
        for line in output.split("\n"):
            line = line.strip()
            if line:
                parts = line.split(" ", 1)
                if len(parts) >= 2:
                    sha = parts[0]
                    message = parts[1] if len(parts) > 1 else ""
                    commits.append(Commit(sha=sha, message=message))
        return commits

    def checkout(self, branch: str) -> GitResult:
        success, output, _ = self._run_git("checkout", branch)
        return GitResult(success=success, message=output)

    def pull(self, remote: str, branch: str) -> GitResult:
        success, output, _ = self._run_git("pull", remote, branch)
        return GitResult(success=success, message=output)

    def fetch(self, remote: str = "origin") -> GitResult:
        success, output, _ = self._run_git("fetch", remote)
        return GitResult(success=success, message=output)

    def cherry_pick(self, commit: str) -> GitResult:
        success, output, code = self._run_git("cherry-pick", commit)
        if not success:
            has_conflict, conflict_files = self.check_conflict()
            return GitResult(
                success=False,
                message=output,
                has_conflict=has_conflict,
                conflict_files=conflict_files,
            )
        return GitResult(success=True, message=output)

    def check_conflict(self) -> Tuple[bool, List[str]]:
        success, output, _ = self._run_git(
            "diff", "--name-only", "--diff-filter=U"
        )
        conflict_files = [f.strip() for f in output.split("\n") if f.strip()]
        return len(conflict_files) > 0, conflict_files

    def is_cherry_pick_in_progress(self) -> bool:
        cherry_pick_head = os.path.join(self.repo_path, ".git", "CHERRY_PICK_HEAD")
        return os.path.exists(cherry_pick_head)

    def continue_cherry_pick(self) -> GitResult:
        success, output, _ = self._run_git("cherry-pick", "--continue")
        if not success:
            has_conflict, conflict_files = self.check_conflict()
            return GitResult(
                success=False,
                message=output,
                has_conflict=has_conflict,
                conflict_files=conflict_files,
            )
        return GitResult(success=True, message=output)

    def skip_cherry_pick(self) -> GitResult:
        success, output, _ = self._run_git("cherry-pick", "--skip")
        return GitResult(success=success, message=output)

    def abort_cherry_pick(self) -> GitResult:
        success, output, _ = self._run_git("cherry-pick", "--abort")
        return GitResult(success=success, message=output)

    def push(self, remote: str, branch: str) -> GitResult:
        success, output, _ = self._run_git("push", remote, branch)
        return GitResult(success=success, message=output)

    def get_commit_info(self, commit: str) -> str:
        success, output, _ = self._run_git("log", "-1", "--format=%s", commit)
        return output if success else ""

    def get_status(self) -> str:
        success, output, _ = self._run_git("status")
        return output if success else ""

    def verify_clean_state(self) -> Tuple[bool, str]:
        if self.is_cherry_pick_in_progress():
            return False, "Cherry-pick in progress"
        success, output, _ = self._run_git("status", "--porcelain")
        if output.strip():
            return False, f"Working directory not clean: {output.strip()}"
        return True, "State is clean"

    def force_clean_state(self) -> GitResult:
        if self.is_cherry_pick_in_progress():
            return self.abort_cherry_pick()
        return GitResult(success=True, message="State is clean")
