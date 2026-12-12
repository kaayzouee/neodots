# SPDX-License-Identifier: GPL-3.0-only
#
# Neodots - Refresh DSH's exact pnpm and dependency store pins.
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

"""Refresh the locked pnpm tarball and fixed-output dependency store hash."""

import argparse
import json
import shutil
import tempfile
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
DEPS = ROOT / "packages/deepseek-harness/deps.json"
FAKE = "sha256-AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA="


def run(*args, **kwargs):
    return subprocess.run(args, cwd=ROOT, text=True, **kwargs)


def refresh_security_lock(source, patch):
    """Resolve the security overrides against this exact upstream lockfile."""
    with tempfile.TemporaryDirectory(prefix="dsh-security-") as tmp:
        tree = Path(tmp) / "source"
        shutil.copytree(source, tree, symlinks=True)
        subprocess.run(["chmod", "-R", "u+w", str(tree)], check=True)
        subprocess.run(
            ["patch", "--batch", "--forward", "-p1", "-i",
             str(patch.with_name("security-overrides.patch"))],
            cwd=tree, check=True,
        )
        run(
            "nix", "shell", ".#deepseek-harness.nodeTool", ".#deepseek-harness.pnpmTool",
            "--no-update-lock-file", "-c", "pnpm", "--dir", str(tree), "install",
            "--lockfile-only", "--ignore-scripts", "--no-frozen-lockfile",
            check=True,
        )
        diff = subprocess.run(
            ["diff", "-u", "--label", "a/pnpm-lock.yaml",
             "--label", "b/pnpm-lock.yaml", str(source / "pnpm-lock.yaml"),
             str(tree / "pnpm-lock.yaml")],
            text=True, capture_output=True,
        )
        if diff.returncode != 1 or not diff.stdout.startswith("--- "):
            raise SystemExit("Expected a generated security lock patch; review overrides")
        # The new diff must apply exactly, without fuzz, to the pinned source.
        subprocess.run(
            ["patch", "--dry-run", "--batch", "--forward", "--fuzz=0", "-p1"],
            input=diff.stdout, text=True, cwd=source, check=True,
        )
        patch.write_text(diff.stdout)
        print("Refreshed DSH security lock patch; review the resulting diff", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--refresh-security-lock", action="store_true",
        help="regenerate the reviewed downstream lock diff for a new upstream revision",
    )
    args = parser.parse_args()
    source = Path(run(
        "nix", "eval", "--no-update-lock-file", "--raw",
        ".#deepseek-harness.src", check=True, capture_output=True,
    ).stdout)
    manifest = json.loads((source / "package.json").read_text())
    manager = re.fullmatch(r"pnpm@(11\.\d+\.\d+)(?:\+sha512\..+)?", manifest["packageManager"])
    if not manager:
        raise SystemExit("Unsupported upstream pnpm version; review the toolchain")
    version = manager.group(1)
    lock = (source / "pnpm-lock.yaml").read_text()
    match = re.search(
        rf"(?m)^  pnpm@{re.escape(version)}:\s*\n"
        r"    resolution: \{integrity: (sha512-[A-Za-z0-9+/]+={0,2})\}",
        lock,
    )
    if not match:
        raise SystemExit("No exact pnpm tarball integrity in upstream lock")
    data = {
        "pnpmVersion": version,
        "pnpmIntegrity": match.group(1),
        "pnpmDepsHash": FAKE,
    }
    DEPS.write_text(json.dumps(data, indent=2) + "\n")
    patch = DEPS.with_name("security-lock.patch")
    if args.refresh_security_lock or not patch.read_text().startswith("--- "):
        refresh_security_lock(source, patch)
    result = run(
        "nix", "build", ".#deepseek-harness.pnpmDeps",
        "--no-update-lock-file", "--no-link", "--print-build-logs",
        stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
    )
    print(result.stdout, end="", flush=True)
    # Only accept an actual mismatch of this dependency derivation, not an
    # unrelated failed fetch or arbitrary output from upstream build scripts.
    mismatches = re.findall(
        r"hash mismatch in fixed-output derivation '[^'\n]*deepseek-harness-pnpm-deps\.drv':\s*"
        r"specified:\s*(sha256-[A-Za-z0-9+/=]+)\s*"
        r"got:\s*(sha256-[A-Za-z0-9+/=]+)",
        result.stdout,
    )
    if result.returncode == 0 or len(mismatches) != 1 or mismatches[0][0] != FAKE:
        raise SystemExit("Expected one DSH dependency-store hash mismatch; review the build log")
    data["pnpmDepsHash"] = mismatches[0][1]
    if not re.fullmatch(r"sha256-[A-Za-z0-9+/]{43}=", data["pnpmDepsHash"]):
        raise SystemExit("Invalid dependency store hash")
    DEPS.write_text(json.dumps(data, indent=2) + "\n")
    print("DSH dependency pins:", json.dumps(data), flush=True)
    run("nix", "build", ".#deepseek-harness.pnpmDeps", "--no-update-lock-file", "--no-link", check=True)


if __name__ == "__main__":
    sys.exit(main())
