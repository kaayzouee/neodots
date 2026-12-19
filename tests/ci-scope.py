#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
#
# Neodots - Route focused CI checks by changed path.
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

"""Select integration suites from a NUL-delimited Git diff."""

import subprocess
import sys
import unittest

SUITES = {"desktop", "recovery", "dsh", "toolchain"}


def select(paths):
    suites = set()
    evaluate = False
    for path in paths:
        if path.endswith(".md") or (path.startswith("docs/") and path.endswith(".txt")):
            continue
        evaluate = True
        if path.startswith(("modules/desktop/", "modules/theming/")) or path in {
            "tests/check-wayland-migration.sh",
            "tests/gnome-wayland-vm.nix",
            "tests/wayland-client-smoke.nix",
        }:
            suites.add("desktop")
        elif path.startswith(("modules/personal/", "secrets/")) or path in {
            ".sops.yaml",
            "modules/system/persistence.nix",
            "tests/security-persistence-vm.nix",
            "tests/sops-recovery.py",
        }:
            suites.add("recovery")
        elif path.startswith("packages/deepseek-harness/") or path in {
            "modules/programs/deepseek-harness.nix",
            "tests/check-dsh-installer.py",
            "tests/check-dsh-update.py",
        }:
            suites.add("dsh")
        elif path.startswith("templates/"):
            suites.add("toolchain")
        else:
            # Shared host/flake files and any unrecognized path run every suite.
            return True, SUITES
    return evaluate, suites


def plan(base):
    if base:
        try:
            diff = subprocess.check_output(
                ["git", "diff", "--name-only", "-z", "--no-renames", base, "HEAD", "--"],
            )
            return select(path for path in diff.decode().split("\0") if path)
        except (subprocess.CalledProcessError, UnicodeError):
            print("Cannot scope this diff; running all suites.", file=sys.stderr)
    return True, SUITES


class RoutingTests(unittest.TestCase):
    def test_docs_only(self):
        self.assertEqual(select(["README.md", "docs/comments/example.txt"]), (False, set()))

    def test_gnome_only(self):
        self.assertEqual(select(["modules/desktop/desktop-gnome.nix"]), (True, {"desktop"}))

    def test_mixed_and_removed_paths(self):
        self.assertEqual(
            select(["tests/security-persistence-vm.nix", "packages/deepseek-harness/old.patch",
                    "templates/cpp/.envrc", "README.md"]),
            (True, {"recovery", "dsh", "toolchain"}),
        )

    def test_shared_and_unknown(self):
        for path in ("flake.lock", "hosts/nixos/home.nix", "tests/default.nix", "docs/new.nix", "new-file"):
            with self.subTest(path=path):
                self.assertEqual(select([path]), (True, SUITES))

    def test_manual(self):
        self.assertEqual(plan(""), (True, SUITES))


if __name__ == "__main__":
    if sys.argv[1:] == ["--self-test"]:
        unittest.main(argv=[sys.argv[0]])
    else:
        evaluate, suites = plan(sys.argv[1])
        print(f"evaluate={str(evaluate).lower()}")
        for suite in sorted(SUITES):
            print(f"{suite}={str(suite in suites).lower()}")
