from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
AUDIT = ROOT / "skills" / "zoz-mode" / "scripts" / "worktree-audit"


def git(cwd: Path, *args: str) -> str:
    proc = subprocess.run(["git", "-C", str(cwd), *args], capture_output=True, text=True, check=True)
    return proc.stdout.strip()


class TestWorktreeAudit(unittest.TestCase):
    def test_classifies_safe_unmerged_and_dirty_worktrees(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            repo = base / "repo"
            repo.mkdir()
            git(repo, "init", "-b", "main")
            git(repo, "config", "user.name", "Test User")
            git(repo, "config", "user.email", "test@example.com")
            (repo / ".gitignore").write_text(".env*\n", encoding="utf-8")
            (repo / "app.txt").write_text("v1\n", encoding="utf-8")
            git(repo, "add", ".")
            git(repo, "commit", "-m", "init")

            # 1. Clean merged worktree with git-ignored .env.local -> safe
            wt_safe = base / "wt-safe"
            git(repo, "worktree", "add", "-b", "feat/merged", str(wt_safe), "main")
            (wt_safe / ".env.local").write_text("SECRET=1\n", encoding="utf-8")

            # 2. Unmerged commit worktree -> hold-wip
            wt_unmerged = base / "wt-unmerged"
            git(repo, "worktree", "add", "-b", "feat/unmerged", str(wt_unmerged), "main")
            (wt_unmerged / "new.txt").write_text("wip\n", encoding="utf-8")
            git(wt_unmerged, "add", "new.txt")
            git(wt_unmerged, "commit", "-m", "wip")

            # 3. Dirty uncommitted worktree -> hold-wip
            wt_dirty = base / "wt-dirty"
            git(repo, "worktree", "add", "-b", "feat/dirty", str(wt_dirty), "main")
            (wt_dirty / "app.txt").write_text("dirty\n", encoding="utf-8")

            proc = subprocess.run(
                [sys.executable, str(AUDIT), "--repo", str(repo), "--default-branch", "main", "--no-gh", "--json"],
                capture_output=True,
                text=True,
            )
            self.assertEqual(proc.returncode, 0, msg=proc.stderr)
            rows = {row["branch"]: row for row in json.loads(proc.stdout)["worktrees"]}

            self.assertEqual(rows["main"]["status"], "main")
            self.assertEqual(rows["feat/merged"]["status"], "safe")
            self.assertEqual(rows["feat/unmerged"]["status"], "hold-wip")
            self.assertEqual(rows["feat/dirty"]["status"], "hold-wip")
            # Read-only guarantee: dirty edit and .env.local untouched.
            self.assertEqual((wt_dirty / "app.txt").read_text(encoding="utf-8"), "dirty\n")
            self.assertTrue((wt_safe / ".env.local").exists())

            # --require-safe gates closure with exit codes.
            req_safe = subprocess.run(
                [sys.executable, str(AUDIT), "--repo", str(repo), "--path", str(wt_safe), "--default-branch", "main", "--no-gh", "--require-safe"],
                capture_output=True,
                text=True,
            )
            self.assertEqual(req_safe.returncode, 0, msg=req_safe.stderr)

            for unsafe_path in (wt_dirty, wt_unmerged, repo, base / "missing"):
                req_fail = subprocess.run(
                    [sys.executable, str(AUDIT), "--repo", str(repo), "--path", str(unsafe_path), "--default-branch", "main", "--no-gh", "--require-safe"],
                    capture_output=True,
                    text=True,
                )
                self.assertEqual(req_fail.returncode, 1, msg=f"expected exit 1 for {unsafe_path}")
                self.assertIn("--require-safe failed", req_fail.stderr)


if __name__ == "__main__":
    unittest.main()
