from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
NEEDS_YOU = ROOT / "skills" / "zoz-mode" / "scripts" / "needs-you"


def run_ny(queue_file: Path, *args: str, env: dict[str, str] | None = None) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(NEEDS_YOU), "--file", str(queue_file), *args],
        capture_output=True,
        text=True,
        env=env,
    )


class TestNeedsYou(unittest.TestCase):
    def test_add_list_priority_resolve_and_clear(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            q = Path(tmp) / "needs-you.json"

            p0 = run_ny(q, "list")
            self.assertEqual(p0.returncode, 0)
            self.assertIn("all clear", p0.stdout)

            p1 = run_ny(
                q,
                "add",
                "--source",
                "epic-42",
                "--kind",
                "action",
                "--title",
                "Add GitHub deploy key",
                "--risk-level",
                "low",
                "--reply-to",
                "term_orch_1",
                "--main",
                "orca_session_id:main-1",
                "--notify",
                "--dry-run",
                "--json",
            )
            self.assertEqual(p1.returncode, 0, msg=p1.stderr)
            d1 = json.loads(p1.stdout)
            self.assertEqual(d1["item"]["id"], "ny-001")
            self.assertTrue(d1["mail"]["dry_run"])
            self.assertIn("orca_session_id:main-1", d1["mail"]["command"])

            p2 = run_ny(
                q,
                "add",
                "--source",
                "epic-42",
                "--kind",
                "review",
                "--title",
                "Approve billing PR #88",
                "--pick",
                "Merge after screenshot check",
                "--evidence",
                "PR #88 checks green",
                "--risk",
                "Changes checkout totals",
                "--risk-level",
                "high",
                "--json",
            )
            self.assertEqual(p2.returncode, 0, msg=p2.stderr)

            p_list = run_ny(q, "list", "--open", "--json")
            items = json.loads(p_list.stdout)["items"]
            self.assertEqual([it["id"] for it in items], ["ny-002", "ny-001"])

            p_res = run_ny(
                q,
                "resolve",
                "ny-001",
                "--answer",
                "Deploy key added to repo settings",
                "--reply",
                "--dry-run",
                "--json",
            )
            self.assertEqual(p_res.returncode, 0, msg=p_res.stderr)
            res_data = json.loads(p_res.stdout)
            self.assertEqual(res_data["item"]["status"], "resolved")
            self.assertIn("term_orch_1", res_data["mail"]["command"])

            p_open = run_ny(q, "list", "--open", "--json")
            self.assertEqual([it["id"] for it in json.loads(p_open.stdout)["items"]], ["ny-002"])

            p_clr = run_ny(q, "clear")
            self.assertEqual(p_clr.returncode, 0)
            p_all = run_ny(q, "list", "--all", "--json")
            self.assertEqual([it["id"] for it in json.loads(p_all.stdout)["items"]], ["ny-002"])

    def test_rejects_unknown_id_and_missing_main(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            q = Path(tmp) / "needs-you.json"
            p_bad = run_ny(q, "resolve", "ny-999", "--answer", "ok")
            self.assertEqual(p_bad.returncode, 2)

            p_nomain = run_ny(
                q,
                "add",
                "--source",
                "s",
                "--kind",
                "decision",
                "--title",
                "Pick A or B",
                "--notify",
                "--dry-run",
            )
            self.assertEqual(p_nomain.returncode, 2)

    def test_friction_kind_is_non_blocking_and_isolated_from_human_list(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            q = Path(tmp) / "needs-you.json"

            p_bad = run_ny(
                q,
                "add",
                "--source",
                "epic-9",
                "--kind",
                "friction",
                "--title",
                "Stale selector in verify-web",
                "--main",
                "orca_session_id:main-1",
                "--notify",
                "--dry-run",
            )
            self.assertEqual(p_bad.returncode, 2)
            self.assertIn("cannot use --notify", p_bad.stderr)

            p_add = run_ny(
                q,
                "add",
                "--source",
                "epic-9",
                "--kind",
                "friction",
                "--title",
                "Stale selector in verify-web",
                "--evidence",
                "verify-web failed on #submit-btn",
                "--json",
            )
            self.assertEqual(p_add.returncode, 0, msg=p_add.stderr)

            p_human = run_ny(q, "list", "--open")
            self.assertEqual(p_human.returncode, 0)
            self.assertIn("all clear", p_human.stdout)

            p_fric = run_ny(q, "list", "--kind", "friction", "--json")
            self.assertEqual(p_fric.returncode, 0, msg=p_fric.stderr)
            fric_items = json.loads(p_fric.stdout)["items"]
            self.assertEqual(len(fric_items), 1)
            self.assertEqual(fric_items[0]["kind"], "friction")

            p_inc = run_ny(q, "list", "--include-friction", "--json")
            self.assertEqual(len(json.loads(p_inc.stdout)["items"]), 1)

    def test_notify_and_reply_fail_loud_when_orca_mail_fails(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            q = tmp_path / "needs-you.json"
            bad_orca = tmp_path / "orca"
            bad_orca.write_text("#!/bin/sh\necho 'orca runtime unreachable' >&2\nexit 1\n", encoding="utf-8")
            bad_orca.chmod(0o755)
            env = {**os.environ, "ORCA_CLI_COMMAND": str(bad_orca)}

            p_add = run_ny(
                q,
                "add",
                "--source",
                "epic-1",
                "--kind",
                "action",
                "--title",
                "Approve deploy",
                "--reply-to",
                "term_orch",
                "--main",
                "orca_session_id:main-1",
                "--notify",
                env=env,
            )
            self.assertEqual(p_add.returncode, 1)
            self.assertIn("orca runtime unreachable", p_add.stderr)

            # Item was persisted despite mail failure; resolve --reply also fails loud.
            p_res = run_ny(q, "resolve", "ny-001", "--answer", "Approved", "--reply", env=env)
            self.assertEqual(p_res.returncode, 1)
            self.assertIn("orca runtime unreachable", p_res.stderr)


if __name__ == "__main__":
    unittest.main()
