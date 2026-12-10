from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DISPATCH = ROOT / "skills" / "zoz-mode" / "scripts" / "dispatch-worker"


def run_dispatch(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run([sys.executable, str(DISPATCH), *args], capture_output=True, text=True)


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


if __name__ == "__main__":
    unittest.main()
