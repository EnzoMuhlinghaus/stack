from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DISPATCH = ROOT / "skills" / "zoz-mode" / "scripts" / "dispatch-worker"

FAKE_ORCA = '''#!/usr/bin/env python3
import json, os, sys

argv = sys.argv[1:]
with open(os.environ["FAKE_ORCA_LOG"], "a", encoding="utf-8") as fh:
    fh.write(" ".join(argv) + "\\n")


def flag(name):
    if name in argv:
        idx = argv.index(name)
        if idx + 1 < len(argv):
            return argv[idx + 1]
    return None


if argv[:2] == ["worktree", "show"]:
    payloads = json.loads(os.environ["FAKE_ORCA_SHOW"])
    print(json.dumps(payloads[flag("--worktree")]))
    sys.exit(0)

print(json.dumps({"ok": True, "result": {}}))
'''

CALLER_ID = "repo-caller::/home/me/caller"
SAME_REPO_ID = "repo-caller::/home/me/feat-85"
OTHER_REPO_ID = "repo-hoardy::/home/me/feat-88"


def worktree_payload(worktree_id: str, parent: str | None, project: str = "github:me/stack") -> dict:
    return {
        "ok": True,
        "result": {
            "worktree": {
                "id": worktree_id,
                "repoId": worktree_id.split("::", 1)[0],
                "projectId": project,
                "displayName": worktree_id.rsplit("/", 1)[-1],
                "parentWorktreeId": parent,
            }
        },
    }


def run_dispatch(
    *args: str, orca_bin: Path | None = None, log: Path | None = None, shows: dict | None = None
) -> subprocess.CompletedProcess[str]:
    env = {**os.environ}
    if orca_bin is not None:
        env["ORCA_CLI_COMMAND"] = str(orca_bin)
    if log is not None:
        env["FAKE_ORCA_LOG"] = str(log)
    if shows is not None:
        env["FAKE_ORCA_SHOW"] = json.dumps(shows)
    return subprocess.run([sys.executable, str(DISPATCH), *args], capture_output=True, text=True, env=env)


def write_fake_orca(tmp: Path) -> tuple[Path, Path]:
    bin_path = tmp / "orca"
    bin_path.write_text(FAKE_ORCA, encoding="utf-8")
    bin_path.chmod(0o755)
    return bin_path, tmp / "orca.log"


def dispatch_args(tmp: Path, *extra: str) -> tuple[str, ...]:
    spec = tmp / "spec.md"
    if not spec.exists():
        spec.write_text("Target: src/app.ts\n", encoding="utf-8")
    return ("--spec-file", str(spec), "--out-spec", str(tmp / "composed.md"), "--task-title", "Fix bug", *extra)


def log_lines(log: Path) -> list[str]:
    if not log.exists():
        return []
    return [line for line in log.read_text(encoding="utf-8").splitlines() if line]


def calls(log: Path, prefix: str) -> list[str]:
    return [line for line in log_lines(log) if line.startswith(prefix)]


def launch_calls(log: Path) -> list[str]:
    return calls(log, "orchestration worker-start")


class TestDispatchWorker(unittest.TestCase):
    def test_rejects_pi_for_visual_and_claude_above_high(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            spec = Path(tmp) / "spec.md"
            spec.write_text("Check Light/Dark screenshots.\n", encoding="utf-8")

            p_vis = run_dispatch(
                "--role", "visual", "--agent", "pi", "--spec-file", str(spec), "--task-title", "UI check", "--dry-run"
            )
            self.assertEqual(p_vis.returncode, 2)
            self.assertIn("visual work", p_vis.stderr)

            for forbidden in ("max", "xhigh", "ultracode"):
                p_claude = run_dispatch(
                    "--role",
                    "worker",
                    "--agent",
                    "claude",
                    "--effort",
                    forbidden,
                    "--spec-file",
                    str(spec),
                    "--task-title",
                    "Fix bug",
                    "--dry-run",
                )
                self.assertEqual(p_claude.returncode, 2, msg=f"expected exit 2 for {forbidden}")
                self.assertIn("max allowed is high", p_claude.stderr)

    def test_composes_worker_reviewer_and_orchestrator_specs(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            spec = Path(tmp) / "spec.md"
            spec.write_text("Target: src/app.ts\n", encoding="utf-8")

            out_rev = Path(tmp) / "rev.md"
            p_rev = run_dispatch(
                "--role",
                "reviewer",
                "--agent",
                "antigravity",
                "--model",
                "gemini-4-neon",
                "--effort",
                "high",
                "--spec-file",
                str(spec),
                "--out-spec",
                str(out_rev),
                "--task-title",
                "Loop review round 1",
                "--time-box",
                "15",
                "--dry-run",
            )
            self.assertEqual(p_rev.returncode, 0, msg=p_rev.stderr)
            rev_payload = json.loads(p_rev.stdout)
            self.assertIn("# Worker Contract", rev_payload["spec_preview"])
            self.assertIn("# Read-Only Fence", rev_payload["spec_preview"])
            self.assertIn("Time box: 15 minutes", rev_payload["spec_preview"])
            self.assertIn("Started at ", rev_payload["spec_preview"])
            self.assertIn("; deadline ", rev_payload["spec_preview"])
            self.assertIn("worker-start", rev_payload["command"])

            out_orch = Path(tmp) / "orch.md"
            p_orch = run_dispatch(
                "--role",
                "orchestrator",
                "--agent",
                "claude",
                "--model",
                "claude-opus-5-5",
                "--effort",
                "medium",
                "--spec-file",
                str(spec),
                "--out-spec",
                str(out_orch),
                "--task-title",
                "Orchestrator: epic #42",
                "--dry-run",
            )
            self.assertEqual(p_orch.returncode, 0, msg=p_orch.stderr)
            orch_payload = json.loads(p_orch.stdout)
            self.assertIn("# Orchestrator Contract", orch_payload["spec_preview"])
            self.assertNotIn("# Read-Only Fence", orch_payload["spec_preview"])

            out_copy = Path(tmp) / "copy.md"
            p_copy = run_dispatch(
                "--role",
                "copywriter",
                "--agent",
                "antigravity",
                "--model",
                "gemini-4-neon",
                "--effort",
                "medium",
                "--spec-file",
                str(spec),
                "--out-spec",
                str(out_copy),
                "--task-title",
                "Copy pass",
                "--dry-run",
            )
            self.assertEqual(p_copy.returncode, 0, msg=p_copy.stderr)
            copy_payload = json.loads(p_copy.stdout)
            self.assertIn("# Read-Only Fence", copy_payload["spec_preview"])
            self.assertIn("# Unslop", copy_payload["spec_preview"])
            self.assertNotIn("disable-model-invocation", copy_payload["spec_preview"])
            self.assertNotIn("Rule numbers are stable ids", copy_payload["spec_preview"])

    def test_parentless_same_repo_worktree_refuses(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            orca, log = write_fake_orca(tmp_path)
            shows = {
                "current": worktree_payload(CALLER_ID, None),
                "feat-85": worktree_payload(SAME_REPO_ID, None),
            }

            proc = run_dispatch(*dispatch_args(tmp_path, "--worktree", "feat-85"), orca_bin=orca, log=log, shows=shows)

            self.assertEqual(proc.returncode, 2, msg=proc.stderr)
            self.assertIn("has no Orca parent", proc.stderr)
            self.assertIn("orca worktree set --worktree feat-85 --parent-worktree <selector>", proc.stderr)
            self.assertIn("--no-parent", proc.stderr)
            self.assertEqual(calls(log, "worktree set"), [])
            self.assertEqual(launch_calls(log), [])

    def test_parent_flag_sets_parent_then_launches(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            orca, log = write_fake_orca(tmp_path)
            shows = {
                "current": worktree_payload(CALLER_ID, None),
                "feat-85": worktree_payload(SAME_REPO_ID, None),
            }

            proc = run_dispatch(
                *dispatch_args(tmp_path, "--worktree", "feat-85", "--parent", "epic-42", "--on", "builder"),
                orca_bin=orca,
                log=log,
                shows=shows,
            )

            self.assertEqual(proc.returncode, 0, msg=proc.stderr)
            lines = log_lines(log)
            set_calls = calls(log, "worktree set")
            self.assertEqual(len(set_calls), 1)
            self.assertIn("--parent-worktree epic-42", set_calls[0])
            self.assertIn("--environment builder", set_calls[0])
            show_calls = calls(log, "worktree show")
            self.assertEqual(len(show_calls), 2)
            self.assertIn("--environment builder", show_calls[0])
            self.assertNotIn("--environment", show_calls[1])
            self.assertEqual(len(launch_calls(log)), 1)
            self.assertLess(lines.index(show_calls[0]), lines.index(set_calls[0]))
            self.assertLess(lines.index(set_calls[0]), lines.index(launch_calls(log)[0]))

    def test_already_parented_worktree_launches_without_set(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            orca, log = write_fake_orca(tmp_path)
            parent = "repo-caller::/home/me/epic-42"
            shows = {
                "current": worktree_payload(CALLER_ID, None),
                "feat-85": worktree_payload(SAME_REPO_ID, parent),
            }

            proc = run_dispatch(*dispatch_args(tmp_path, "--worktree", "feat-85"), orca_bin=orca, log=log, shows=shows)

            self.assertEqual(proc.returncode, 0, msg=proc.stderr)
            self.assertEqual(calls(log, "worktree set"), [])
            self.assertEqual(len(launch_calls(log)), 1)

    def test_cross_repo_worktree_is_exempt(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            orca, log = write_fake_orca(tmp_path)
            shows = {
                "current": worktree_payload(CALLER_ID, None, project="github:me/stack"),
                "feat-88": worktree_payload(OTHER_REPO_ID, None, project="github:me/other"),
            }

            proc = run_dispatch(
                *dispatch_args(tmp_path, "--worktree", "feat-88", "--dry-run"),
                orca_bin=orca,
                log=log,
                shows=shows,
            )

            self.assertEqual(proc.returncode, 0, msg=proc.stderr)
            parent = json.loads(proc.stdout)["parent"]
            self.assertEqual(parent["status"], "cross-repo")
            self.assertEqual(calls(log, "worktree set"), [])

            proc = run_dispatch(*dispatch_args(tmp_path, "--worktree", "feat-88"), orca_bin=orca, log=log, shows=shows)
            self.assertEqual(proc.returncode, 0, msg=proc.stderr)
            self.assertEqual(calls(log, "worktree set"), [])
            self.assertEqual(len(launch_calls(log)), 1)

    def test_selector_resolving_to_caller_worktree_is_exempt(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            orca, log = write_fake_orca(tmp_path)
            selector = f"path:{CALLER_ID.split('::', 1)[1]}"
            shows = {
                "current": worktree_payload(CALLER_ID, None),
                selector: worktree_payload(CALLER_ID, None),
            }

            proc = run_dispatch(
                *dispatch_args(tmp_path, "--worktree", selector, "--dry-run"),
                orca_bin=orca,
                log=log,
                shows=shows,
            )

            self.assertEqual(proc.returncode, 0, msg=proc.stderr)
            parent = json.loads(proc.stdout)["parent"]
            self.assertEqual(parent["status"], "caller-worktree")
            self.assertEqual(calls(log, "worktree set"), [])

            proc = run_dispatch(*dispatch_args(tmp_path, "--worktree", selector), orca_bin=orca, log=log, shows=shows)
            self.assertEqual(proc.returncode, 0, msg=proc.stderr)
            self.assertEqual(calls(log, "worktree set"), [])
            self.assertEqual(len(launch_calls(log)), 1)

    def test_no_parent_escape_hatch_launches(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            orca, log = write_fake_orca(tmp_path)
            shows = {
                "current": worktree_payload(CALLER_ID, None),
                "feat-85": worktree_payload(SAME_REPO_ID, None),
            }

            proc = run_dispatch(
                *dispatch_args(tmp_path, "--worktree", "feat-85", "--no-parent"), orca_bin=orca, log=log, shows=shows
            )

            self.assertEqual(proc.returncode, 0, msg=proc.stderr)
            self.assertEqual(calls(log, "worktree set"), [])
            self.assertEqual(len(launch_calls(log)), 1)

            both = run_dispatch(
                *dispatch_args(tmp_path, "--worktree", "feat-85", "--no-parent", "--parent", "epic-42"),
                orca_bin=orca,
                log=log,
                shows=shows,
            )
            self.assertEqual(both.returncode, 2)
            self.assertIn("not allowed with argument", both.stderr)

    def test_current_skips_worktree_lookup(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            orca, log = write_fake_orca(tmp_path)

            proc = run_dispatch(*dispatch_args(tmp_path), orca_bin=orca, log=log, shows={})

            self.assertEqual(proc.returncode, 0, msg=proc.stderr)
            self.assertEqual(calls(log, "worktree show"), [])
            self.assertEqual(len(launch_calls(log)), 1)

    def test_dry_run_reports_parent_check_without_setting(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            orca, log = write_fake_orca(tmp_path)
            shows = {
                "current": worktree_payload(CALLER_ID, None),
                "feat-85": worktree_payload(SAME_REPO_ID, None),
            }

            refused = run_dispatch(
                *dispatch_args(tmp_path, "--worktree", "feat-85", "--dry-run"), orca_bin=orca, log=log, shows=shows
            )
            self.assertEqual(refused.returncode, 2)
            self.assertEqual(json.loads(refused.stdout)["parent"]["status"], "refused")
            self.assertIn("has no Orca parent", refused.stderr)
            self.assertEqual(calls(log, "worktree set"), [])
            self.assertEqual(launch_calls(log), [])

            repaired = run_dispatch(
                *dispatch_args(tmp_path, "--worktree", "feat-85", "--parent", "epic-42", "--dry-run"),
                orca_bin=orca,
                log=log,
                shows=shows,
            )
            self.assertEqual(repaired.returncode, 0, msg=repaired.stderr)
            parent = json.loads(repaired.stdout)["parent"]
            self.assertEqual(parent["status"], "would-set")
            self.assertIn("--parent-worktree", parent["set_command"])
            self.assertEqual(calls(log, "worktree set"), [])
            self.assertEqual(launch_calls(log), [])

    def test_role_defaults_populate_agent_model_and_effort(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            expected = {
                "worker": ("pi", "opencode-go/deepseek-v4.1-flash-fast", "high"),
                "orchestrator": ("claude", "claude-opus-5-5", "medium"),
                "visual": ("claude", "sonnet", "medium"),
                "reviewer": ("antigravity", "gemini-4-neon", "high"),
                "copywriter": ("antigravity", "gemini-4-neon", "medium"),
            }
            for role, (agent, model, effort) in expected.items():
                proc = run_dispatch(*dispatch_args(tmp_path, "--role", role, "--dry-run"))
                self.assertEqual(proc.returncode, 0, msg=f"{role}: {proc.stderr}")
                cmd = json.loads(proc.stdout)["command"]
                self.assertEqual(cmd[cmd.index("--agent") + 1], agent, msg=role)
                self.assertEqual(cmd[cmd.index("--model") + 1], model, msg=role)
                self.assertEqual(cmd[cmd.index("--effort") + 1], effort, msg=role)

            # Overriding --agent to a different agent must not inherit the default role's model/effort.
            override = run_dispatch(*dispatch_args(tmp_path, "--role", "worker", "--agent", "claude", "--dry-run"))
            self.assertEqual(override.returncode, 0, msg=override.stderr)
            cmd = json.loads(override.stdout)["command"]
            self.assertEqual(cmd[cmd.index("--agent") + 1], "claude")
            self.assertNotIn("--model", cmd)
            self.assertNotIn("--effort", cmd)

    def test_as_resolves_short_model_names(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            flash = "opencode-go/deepseek-v4.1-flash-fast"
            cases = [
                (("--as", "flash"), "pi", flash, "high"),
                (("--as", "sonnet"), "claude", "sonnet", "medium"),
                (("--as", "opus"), "claude", "opus", "medium"),
                (("--as", "neon"), "antigravity", "gemini-4-neon", "high"),
                (("--as", "flash", "--effort", "max"), "pi", flash, "max"),
                (("--as", "opus", "--role", "visual"), "claude", "opus", "medium"),
                (("--as", "neon", "--role", "copywriter"), "antigravity", "gemini-4-neon", "medium"),
            ]
            for extra, agent, model, effort in cases:
                proc = run_dispatch(*dispatch_args(tmp_path, *extra, "--dry-run"))
                self.assertEqual(proc.returncode, 0, msg=f"{extra}: {proc.stderr}")
                cmd = json.loads(proc.stdout)["command"]
                self.assertEqual(cmd[cmd.index("--agent") + 1], agent, msg=extra)
                self.assertEqual(cmd[cmd.index("--model") + 1], model, msg=extra)
                self.assertEqual(cmd[cmd.index("--effort") + 1], effort, msg=extra)

    def test_as_rejects_unknown_names_conflicts_and_policy_violations(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            cases = [
                (("--as", "gpt"), "invalid choice"),
                (("--as", "sonnet", "--agent", "pi"), "cannot be combined"),
                (("--as", "sonnet", "--model", "opus"), "cannot be combined"),
                (("--as", "opus", "--effort", "max"), "max allowed is high"),
                (("--as", "flash", "--role", "visual"), "never pi"),
            ]
            for extra, message in cases:
                proc = run_dispatch(*dispatch_args(tmp_path, *extra, "--dry-run"))
                self.assertEqual(proc.returncode, 2, msg=extra)
                self.assertIn(message, proc.stderr, msg=extra)

    def test_rejects_spec_and_out_spec_inside_git_repo(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            repo = base / "repo"
            repo.mkdir()
            subprocess.run(["git", "-C", str(repo), "init", "-b", "main"], check=True, capture_output=True)

            inside_spec = repo / "task-spec.md"
            inside_spec.write_text("Target: src/app.ts\n", encoding="utf-8")
            p_in = run_dispatch("--spec-file", str(inside_spec), "--task-title", "Fix bug", "--dry-run")
            self.assertEqual(p_in.returncode, 2)
            self.assertIn("--spec-file must live outside the git repository", p_in.stderr)

            outside_spec = base / "outside-spec.md"
            outside_spec.write_text("Target: src/app.ts\n", encoding="utf-8")
            inside_out = repo / "nested" / "composed.md"
            p_out = run_dispatch(
                "--spec-file", str(outside_spec), "--out-spec", str(inside_out), "--task-title", "Fix bug", "--dry-run"
            )
            self.assertEqual(p_out.returncode, 2)
            self.assertIn("--out-spec must live outside the git repository", p_out.stderr)
            self.assertFalse(inside_out.exists())


if __name__ == "__main__":
    unittest.main()
