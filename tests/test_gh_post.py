from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
GH_POST = ROOT / "skills" / "leaving-pr-comments" / "scripts" / "gh-post"
EM_DASH = "\u2014"

FAKE_GH = '''#!/usr/bin/env python3
import json, os, sys

argv = sys.argv[1:]
if argv[:2] == ["api", "graphql"]:
    print(os.environ["FAKE_GH_PR"])
    sys.exit(0)
if argv[:2] == ["pr", "checks"]:
    print(os.environ["FAKE_GH_CHECKS"])
    sys.exit(int(os.environ.get("FAKE_GH_CHECKS_EXIT", "0")))
if argv[:2] == ["pr", "merge"]:
    with open(os.environ["FAKE_GH_LOG"], "a", encoding="utf-8") as fh:
        fh.write(" ".join(argv) + "\\n")
    sys.exit(0)
sys.exit(1)
'''


def run_gh_post(*args: str, env: dict[str, str] | None = None) -> subprocess.CompletedProcess[str]:
    return subprocess.run([sys.executable, str(GH_POST), *args], capture_output=True, text=True, env=env)


def make_pr_payload(
    *,
    state: str = "OPEN",
    is_draft: bool = False,
    mergeable: str = "MERGEABLE",
    merge_state: str = "CLEAN",
    review_decision: str = "",
    unresolved: int = 0,
) -> str:
    threads = [{"isResolved": False} for _ in range(unresolved)] + [{"isResolved": True}]
    return json.dumps({
        "data": {
            "repository": {
                "pullRequest": {
                    "url": "https://github.com/acme/web/pull/42",
                    "state": state,
                    "isDraft": is_draft,
                    "mergeable": mergeable,
                    "mergeStateStatus": merge_state,
                    "reviewDecision": review_decision,
                    "headRefOid": "abc1234",
                    "reviewThreads": {"nodes": threads},
                }
            }
        }
    })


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

    def test_pr_create_passes_attach_through_to_gh(self) -> None:
        proc = run_gh_post(
            "pr-create",
            "--title",
            "fix: avoid nil panic",
            "--body",
            "![before](./before.png)",
            "--attach",
            "./before.png#Before",
            "--attach",
            "./after.png",
            "--dry-run",
        )
        self.assertEqual(proc.returncode, 0, msg=proc.stderr)
        command = json.loads(proc.stdout)["command"]
        self.assertEqual(
            command[command.index("--attach") :],
            ["--attach", "./before.png#Before", "--attach", "./after.png", "--body-file", "<body-file>"],
        )

    def test_pr_edit_allows_title_only_and_rejects_empty(self) -> None:
        p_ok = run_gh_post("pr-edit", "42", "--repo", "acme/web", "--title", "fix: clearer title", "--dry-run")
        self.assertEqual(p_ok.returncode, 0, msg=p_ok.stderr)
        payload = json.loads(p_ok.stdout)
        self.assertEqual(payload["command"], ["gh", "pr", "edit", "42", "--title", "fix: clearer title", "-R", "acme/web"])

        p_empty = run_gh_post("pr-edit", "42", "--repo", "acme/web", "--dry-run")
        self.assertEqual(p_empty.returncode, 2)

    def test_rejects_comment_callout_in_pr_desc_and_bad_comment_structure(self) -> None:
        callout = "> [!NOTE]\n> \U0001f916 **Gemini 4 Neon responding on behalf of Enzo**\n\nBody."
        p_pr = run_gh_post("pr-create", "--title", "fix: test", "--body", callout, "--dry-run")
        self.assertEqual(p_pr.returncode, 2)
        self.assertIn("PR descriptions must not contain", p_pr.stderr)

        p_dup = run_gh_post(
            "pr-comment", "42", "--model", "Gemini 4 Neon", "--user", "Enzo", "--body", f"{callout}\n\n{callout}", "--dry-run"
        )
        self.assertEqual(p_dup.returncode, 2)
        self.assertIn("duplicate comment attribution", p_dup.stderr)

        p_hr = run_gh_post(
            "pr-comment", "42", "--model", "Gemini 4 Neon", "--user", "Enzo", "--body", "---\n\nActual reply.", "--dry-run"
        )
        self.assertEqual(p_hr.returncode, 2)
        self.assertIn("horizontal rule", p_hr.stderr)

    def test_pr_merge_enforces_merge_gate_and_rejects_admin(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            fake_gh = tmp_path / "gh"
            fake_gh.write_text(FAKE_GH, encoding="utf-8")
            fake_gh.chmod(0o755)
            log = tmp_path / "merge.log"

            def env_for(pr_json: str, checks: list[dict[str, str]], checks_exit: int = 0) -> dict[str, str]:
                return {
                    **os.environ,
                    "GH_CLI_COMMAND": str(fake_gh),
                    "FAKE_GH_PR": pr_json,
                    "FAKE_GH_CHECKS": json.dumps(checks),
                    "FAKE_GH_CHECKS_EXIT": str(checks_exit),
                    "FAKE_GH_LOG": str(log),
                }

            green_checks = [{"name": "check", "bucket": "pass"}]
            bad_cases = [
                ("BEHIND", make_pr_payload(merge_state="BEHIND"), green_checks, 0, "BEHIND"),
                ("DIRTY", make_pr_payload(merge_state="DIRTY", mergeable="CONFLICTING"), green_checks, 0, "DIRTY"),
                ("draft", make_pr_payload(is_draft=True), green_checks, 0, "draft"),
                ("changes requested", make_pr_payload(review_decision="CHANGES_REQUESTED"), green_checks, 0, "requests changes"),
                ("unresolved", make_pr_payload(unresolved=2), green_checks, 0, "2 unresolved"),
                ("failing check", make_pr_payload(), [{"name": "ci", "bucket": "fail"}], 1, "ci=fail"),
                ("pending check", make_pr_payload(), [{"name": "ci", "bucket": "pending"}], 8, "ci=pending"),
            ]
            for label, pr_json, checks, chk_exit, needle in bad_cases:
                proc = run_gh_post(
                    "pr-merge", "42", "--repo", "acme/web", "--delete-branch",
                    env=env_for(pr_json, checks, chk_exit),
                )
                self.assertEqual(proc.returncode, 2, msg=f"expected exit 2 for {label}")
                self.assertIn(needle, proc.stderr, msg=label)
            self.assertFalse(log.exists())

            # --admin flag does not exist on pr-merge.
            p_admin = run_gh_post("pr-merge", "42", "--repo", "acme/web", "--admin")
            self.assertEqual(p_admin.returncode, 2)

            # Clean PR merges cleanly.
            p_ok = run_gh_post(
                "pr-merge", "42", "--repo", "acme/web", "--method", "squash", "--delete-branch",
                env=env_for(make_pr_payload(), green_checks, 0),
            )
            self.assertEqual(p_ok.returncode, 0, msg=p_ok.stderr)
            self.assertEqual(log.read_text(encoding="utf-8").strip(), "pr merge 42 -R acme/web --squash --delete-branch")


if __name__ == "__main__":
    unittest.main()
