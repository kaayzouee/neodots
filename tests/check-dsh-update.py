# SPDX-License-Identifier: GPL-3.0-only
#
# Neodots - Regression checks for DSH security lock regeneration.
#
# Copyright (C) 2026 kaayzouee
# Author: https://github.com/kaayzouee
#
# This program is free software: you can redistribute it and/or modify it
# under the terms of the GNU General Public License as published by the
# Free Software Foundation, version 3 of the License.
#
# This program is distributed in the hope that it will be useful, but
# WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE. See the GNU General
# Public License for more details.
#
# You should have received a copy of the GNU General Public License along
# with this program. If not, see <https://www.gnu.org/licenses/>.

"""Exercise real patch/diff handling without Nix, pnpm or network access."""

import importlib.util
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location(
    "dsh_update", ROOT / "packages/deepseek-harness/update-deps.py"
)
UPDATE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(UPDATE)


class SecurityLockRefresh(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.source = self.root / "source"
        self.source.mkdir()
        self.lock = self.source / "pnpm-lock.yaml"
        self.lock.write_text("upstream: new\nversion: vulnerable\n")
        (self.source / "pnpm-workspace.yaml").write_text("overrides:\n  package: old\n")
        self.security_lock = self.root / "security-lock.patch"
        self.security_lock.write_text("--- a/pnpm-lock.yaml\n+++ b/pnpm-lock.yaml\nstale\n")
        (self.root / "security-overrides.patch").write_text(
            "--- a/pnpm-workspace.yaml\n+++ b/pnpm-workspace.yaml\n"
            "@@ -1,2 +1,2 @@\n overrides:\n-  package: old\n+  package: safe\n"
        )

    def resolve(self, *args, **kwargs):
        self.assertIn("--lockfile-only", args)
        self.assertIn("--ignore-scripts", args)
        self.assertIn("--no-frozen-lockfile", args)
        self.assertIn("--no-update-lock-file", args)
        self.assertTrue(kwargs["check"])
        tree = Path(args[args.index("--dir") + 1])
        self.assertEqual(
            (tree / "pnpm-workspace.yaml").read_text(), "overrides:\n  package: safe\n"
        )
        (tree / "pnpm-lock.yaml").write_text("upstream: new\nversion: safe\n")

    def test_regenerates_existing_stale_patch(self):
        with patch.object(UPDATE, "run", side_effect=self.resolve) as resolve:
            UPDATE.refresh_security_lock(self.source, self.security_lock)
        resolve.assert_called_once()
        self.assertEqual(self.lock.read_text(), "upstream: new\nversion: vulnerable\n")
        subprocess.run(
            ["patch", "--batch", "--forward", "--fuzz=0", "-p1",
             "-i", str(self.security_lock)],
            cwd=self.source, check=True,
        )
        self.assertEqual(self.lock.read_text(), "upstream: new\nversion: safe\n")

    def test_no_diff_fails_closed(self):
        original = self.security_lock.read_text()
        with patch.object(UPDATE, "run"):
            with self.assertRaises(SystemExit):
                UPDATE.refresh_security_lock(self.source, self.security_lock)
        self.assertEqual(self.security_lock.read_text(), original)

    def test_override_failure_does_not_resolve(self):
        (self.source / "pnpm-workspace.yaml").write_text("unrelated: true\n")
        original = self.security_lock.read_text()
        with patch.object(UPDATE, "run") as resolve:
            with self.assertRaises(subprocess.CalledProcessError):
                UPDATE.refresh_security_lock(self.source, self.security_lock)
        resolve.assert_not_called()
        self.assertEqual(self.security_lock.read_text(), original)


if __name__ == "__main__":
    unittest.main()
