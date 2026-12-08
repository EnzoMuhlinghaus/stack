from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "skills" / "babysit-pr" / "scripts"))

import pr_wait_policy as pwp  # noqa: E402


class TestPrWaitPolicy(unittest.TestCase):
    def test_parse_pr_ref_url_and_number(self) -> None:
        self.assertEqual(pwp.parse_pr_ref("https://github.com/acme/web/pull/42/files", None), ("acme/web", 42))
        self.assertEqual(pwp.parse_pr_ref("#17", "acme/web"), ("acme/web", 17))
        self.assertEqual(pwp.parse_pr_ref("9", None), (None, 9))

    def test_parse_pr_ref_rejects_invalid(self) -> None:
        for bad in (None, "", "0", "-5", "abc", "https://example.com/pull/1"):
            with self.assertRaises(ValueError):
                pwp.parse_pr_ref(bad, None)
        with self.assertRaises(ValueError):
            pwp.parse_pr_ref("12", "not-a-repo")

    def test_collapse_checks_keeps_worst_bucket(self) -> None:
        rows = [
            {"name": "ci/test", "bucket": "pass", "link": "https://a"},
            {"name": "ci/test", "bucket": "fail", "link": "https://b"},
            {"name": "ci/lint", "bucket": "pending", "link": "https://c"},
            {"name": "ci/lint", "bucket": "pass", "link": "https://d"},
        ]
        collapsed = pwp.collapse_checks(rows)
        self.assertEqual(collapsed["ci/test"]["bucket"], "fail")
        self.assertEqual(collapsed["ci/test"]["link"], "https://b")
        self.assertEqual(collapsed["ci/lint"]["bucket"], "pending")

    def test_bot_name_matching(self) -> None:
        gating = ("review-bot",)
        advisory = ("advisory-bot",)
        self.assertEqual(pwp.bot_name("Review-Bot[bot]", gating, advisory), "review-bot")
        self.assertEqual(pwp.bot_name("Advisory-Bot Check", gating, advisory), "advisory-bot")
        self.assertIsNone(pwp.bot_name("ci/test", gating, advisory))

    def test_verdict_and_headline(self) -> None:
        body = "<!-- hidden -->\n## **Human review needed**\n**Verdict:** Needs changes\n"
        self.assertEqual(pwp.headline(body), "Human review needed")
        self.assertEqual(pwp.verdict(body), "Verdict: Needs changes")

    def test_decide_stop_dirty_and_failures(self) -> None:
        d = pwp.decide_stop(
            until="ready",
            merge_state="DIRTY",
            base="main",
            short="abc1234",
            fail_lines=[],
            green=True,
            reviewed=["review-bot"],
            gating_bots=("review-bot",),
            unresolved=[],
            summary="1 pass",
            behind_suffix="",
        )
        self.assertEqual(d.code, 1)
        self.assertIn("DIRTY", d.lines[0])

        d_fail = pwp.decide_stop(
            until="ready",
            merge_state="CLEAN",
            base="main",
            short="abc1234",
            fail_lines=["required check failed: test https://ci"],
            green=False,
            reviewed=[],
            gating_bots=(),
            unresolved=[],
            summary="1 fail",
            behind_suffix="",
        )
        self.assertEqual(d_fail.code, 1)
        self.assertEqual(d_fail.lines, ("required check failed: test https://ci",))

    def test_decide_stop_waits_for_gating_bot_only(self) -> None:
        d_wait = pwp.decide_stop(
            until="ready",
            merge_state="CLEAN",
            base="main",
            short="abc1234",
            fail_lines=[],
            green=True,
            reviewed=[],
            gating_bots=("review-bot",),
            unresolved=[],
            summary="2 pass",
            behind_suffix="",
        )
        self.assertIsNone(d_wait.code)

        d_green = pwp.decide_stop(
            until="green",
            merge_state="CLEAN",
            base="main",
            short="abc1234",
            fail_lines=[],
            green=True,
            reviewed=[],
            gating_bots=("review-bot",),
            unresolved=[],
            summary="2 pass",
            behind_suffix="",
        )
        self.assertEqual(d_green.code, 0)
        self.assertTrue(d_green.mark_checks_reported)

    def test_decide_stop_blocks_on_unresolved_and_behind(self) -> None:
        d_threads = pwp.decide_stop(
            until="ready",
            merge_state="CLEAN",
            base="main",
            short="abc1234",
            fail_lines=[],
            green=True,
            reviewed=["review-bot"],
            gating_bots=("review-bot",),
            unresolved=["https://github.com/a/b/pull/1#discussion_r1"],
            summary="2 pass",
            behind_suffix="",
        )
        self.assertEqual(d_threads.code, 1)
        self.assertIn("unresolved threads", d_threads.lines[0])

        d_behind = pwp.decide_stop(
            until="ready",
            merge_state="BEHIND",
            base="main",
            short="abc1234",
            fail_lines=[],
            green=True,
            reviewed=[],
            gating_bots=(),
            unresolved=[],
            summary="2 pass",
            behind_suffix="; 2 commits behind main",
        )
        self.assertEqual(d_behind.code, 1)
        self.assertIn("BEHIND", d_behind.lines[0])

    def test_decide_stop_ready_success(self) -> None:
        d_ok = pwp.decide_stop(
            until="ready",
            merge_state="CLEAN",
            base="main",
            short="abc1234",
            fail_lines=[],
            green=True,
            reviewed=["review-bot"],
            gating_bots=("review-bot",),
            unresolved=[],
            summary="2 pass",
            behind_suffix="",
        )
        self.assertEqual(d_ok.code, 0)
        self.assertTrue(d_ok.mark_checks_reported)
        self.assertTrue(d_ok.lines[0].startswith("ready on abc1234:"))


if __name__ == "__main__":
    unittest.main()
