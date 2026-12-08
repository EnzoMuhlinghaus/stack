from __future__ import annotations

import json
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
GH_POST = ROOT / "skills" / "leaving-pr-comments" / "scripts" / "gh-post"
EM_DASH = "\u2014"


def run_gh_post(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run([sys.executable, str(GH_POST), *args], capture_output=True, text=True)


class TestGhPost(unittest.TestCase):
    def test_rejects_em_dash_in_body_and_title(self) -> None:
        proc = run_gh_post("check", "--title", f"bad {EM_DASH} title", "--body", f"line1\nbad {EM_DASH} body")
        self.assertEqual(proc.returncode, 2)
        self.assertIn("title:1:5: em-dash", proc.stderr)
        self.assertIn("body:2:5: em-dash", proc.stderr)

    def test_rejects_secrets_without_printing_value(self) -> None:
        fake_gh = "ghp_" + "A" * 36
        fake_key = "sk-proj-" + "B" * 30
        for secret in (fake_gh, fake_key, "AKIA1234567890ABCDEF", "-----BEGIN RSA PRIVATE KEY-----"):
            proc = run_gh_post("check", "--body", f"token: {secret}")
            self.assertEqual(proc.returncode, 2, msg=f"failed to reject {secret[:8]}")
            self.assertNotIn(secret, proc.stderr)

    def test_pr_comment_prepends_attribution(self) -> None:
        proc = run_gh_post(
            "pr-comment",
            "42",
            "--repo",
            "acme/web",
            "--model",
            "Gemini 4 Neon",
            "--user",
            "Enzo",
            "--body",
            "Fixed in commit abc1234.",
            "--dry-run",
        )
        self.assertEqual(proc.returncode, 0, msg=proc.stderr)
        payload = json.loads(proc.stdout)
        self.assertEqual(payload["command"][:5], ["gh", "pr", "comment", "42", "-R"])
        self.assertTrue(payload["body"].startswith("> [!NOTE]\n> \U0001f916 **Gemini 4 Neon responding on behalf of Enzo**\n\n"))
        self.assertIn("Fixed in commit abc1234.", payload["body"])

    def test_pr_comment_requires_model_and_user_without_no_attribution(self) -> None:
        proc = run_gh_post("pr-comment", "42", "--body", "Hello", "--dry-run")
        self.assertEqual(proc.returncode, 2)

    def test_pr_create_does_not_prepend_comment_attribution(self) -> None:
        proc = run_gh_post(
            "pr-create",
            "--title",
            "fix: avoid nil panic",
            "--body",
            "Problem: crashed on empty payload.",
            "--dry-run",
        )
        self.assertEqual(proc.returncode, 0, msg=proc.stderr)
        payload = json.loads(proc.stdout)
        self.assertNotIn("[!NOTE]", payload["body"])
        self.assertEqual(payload["body"], "Problem: crashed on empty payload.\n")


if __name__ == "__main__":
    unittest.main()
