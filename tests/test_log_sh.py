from __future__ import annotations

import re
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LOG_SH = ROOT / "skills" / "zoz-mode" / "scripts" / "log.sh"


class TestLogSh(unittest.TestCase):
    def test_header_append_flattening_and_formula_escape(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tsv = Path(tmp) / "nested" / "decisions.tsv"
            p1 = subprocess.run(
                [str(LOG_SH), str(tsv), "issue-1", "Split\tpolicy\nmodule", "Testable", "commit abc", "tests pass"],
                capture_output=True,
                text=True,
            )
            self.assertEqual(p1.returncode, 0, msg=p1.stderr)

            p2 = subprocess.run(
                [str(LOG_SH), str(tsv), "=SUM(A1)", "+1 fix", "-reverted", "@mention", "open"],
                capture_output=True,
                text=True,
            )
            self.assertEqual(p2.returncode, 0, msg=p2.stderr)

            lines = tsv.read_text(encoding="utf-8").splitlines()
            self.assertEqual(len(lines), 3)
            self.assertEqual(lines[0], "ts\tphase\tdecision\twhy\tevidence\tresult")

            row1 = lines[1].split("\t")
            self.assertEqual(len(row1), 6)
            self.assertRegex(row1[0], re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$"))
            self.assertEqual(row1[2], "Split policy module")

            row2 = lines[2].split("\t")
            self.assertEqual(row2[1:5], ["'=SUM(A1)", "'+1 fix", "'-reverted", "'@mention"])


if __name__ == "__main__":
    unittest.main()
