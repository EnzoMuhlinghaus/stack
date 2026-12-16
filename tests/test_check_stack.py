from __future__ import annotations

import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CHECK_STACK = ROOT / "scripts" / "check-stack"
EM_DASH = "\u2014"


def copy_repo(dest: Path) -> Path:
    target = dest / "stack"
    shutil.copytree(
        ROOT,
        target,
        ignore=shutil.ignore_patterns(".git", "__pycache__", "*.pyc"),
    )
    return target


def run_check(repo: Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(CHECK_STACK), "--root", str(repo), "--skip-tests"],
        capture_output=True,
        text=True,
    )


class TestCheckStack(unittest.TestCase):
    def test_passes_on_clean_copy_and_catches_drift(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = copy_repo(Path(tmp))
            ok = run_check(repo)
            self.assertEqual(ok.returncode, 0, msg=ok.stderr)

            # 1. Model routing drift in README.md is caught against dispatch-worker ROLE_DEFAULTS.
            readme = repo / "README.md"
            orig_readme = readme.read_text(encoding="utf-8")
            readme.write_text(
                orig_readme.replace("opencode-go/deepseek-v4.1-flash-fast", "opencode-go/stale-model"),
                encoding="utf-8",
            )
            p_model = run_check(repo)
            self.assertEqual(p_model.returncode, 1)
            self.assertIn("missing default model `opencode-go/deepseek-v4.1-flash-fast`", p_model.stderr)
            readme.write_text(orig_readme, encoding="utf-8")

            # 2. Missing explicit-command skill in README.md is caught against frontmatter.
            readme.write_text(orig_readme.replace("`unslop`, ", ""), encoding="utf-8")
            p_exp = run_check(repo)
            self.assertEqual(p_exp.returncode, 1)
            self.assertIn("explicit-command skills list missing: unslop", p_exp.stderr)
            readme.write_text(orig_readme, encoding="utf-8")

            # 3. Unlisted executable script is caught by the structural enforcement table check.
            extra_script = repo / "scripts" / "unlisted-tool"
            extra_script.write_text("#!/bin/sh\nexit 0\n", encoding="utf-8")
            extra_script.chmod(0o755)
            p_script = run_check(repo)
            self.assertEqual(p_script.returncode, 1)
            self.assertIn("structural enforcement table missing script(s): scripts/unlisted-tool", p_script.stderr)
            extra_script.unlink()

            # 4. Forbidden em-dash and broken relative link are caught.
            readme.write_text(orig_readme + f"\nBad {EM_DASH} dash and [missing](skills/nope/SKILL.md).\n", encoding="utf-8")
            p_prose = run_check(repo)
            self.assertEqual(p_prose.returncode, 1)
            self.assertIn("forbidden em-dash", p_prose.stderr)
            self.assertIn("broken link 'skills/nope/SKILL.md'", p_prose.stderr)


if __name__ == "__main__":
    unittest.main()
