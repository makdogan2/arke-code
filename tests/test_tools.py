"""Workspace tools that run programs."""

import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from tools import Workspace  # noqa: E402


class RunTests(unittest.TestCase):
    def test_output_keeps_non_ascii_text(self):
        with tempfile.TemporaryDirectory() as tmp:
            Path(tmp, "hello.py").write_text('print("Çay Saati, ŞEKER, ğüıö")\n', encoding="utf-8")
            out = Workspace(tmp, confirm=lambda summary, preview: True).run_python("hello.py")
        self.assertIn("Çay Saati, ŞEKER, ğüıö", out)


if __name__ == "__main__":
    unittest.main()
