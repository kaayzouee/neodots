<!--
SPDX-License-Identifier: GPL-3.0-only

Neodots - Roadmap for the layout of the packages/ directory.

Copyright (C) 2026 kaayzouee
Author: https://github.com/kaayzouee

This program is free software: you can redistribute it and/or modify it
under the terms of the GNU General Public License as published by the
Free Software Foundation, version 3 of the License.

This program is distributed in the hope that it will be useful, but
WITHOUT ANY WARRANTY; without even the implied warranty of
MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE. See the GNU General
Public License for more details.

You should have received a copy of the GNU General Public License along
with this program. If not, see <https://www.gnu.org/licenses/>.
-->

# Neodots Package Structure

The package-layout migration is complete. The inventory below reflects the
current repository; the verification ledger is historical migration evidence.

## Goal

Make `packages/` behave like a small, repository-local nixpkgs tree:

- `packages/<name>/default.nix` defines one custom derivation.
- Generated dependency expressions belong beside the derivation they serve.
- System package selection belongs in NixOS modules, not in `packages/`.
- Home Manager package selection stays with the Home Manager configuration that owns it.
- Avoid separate `packages/home` and `packages/system` trees unless a real need appears.

## Phase 1 — Package taxonomy

- [x] Decide that `packages/` contains derivations, not installation lists.
- [x] Keep package selection in modules.
- [x] Keep Home Manager-only package selection in Home Manager modules/configuration.

## Phase 2 — Migrate custom derivations

The custom packages use a nixpkgs-style layout, with patches and generated
dependency expressions beside their derivation:

```
packages/
├── deepseek-harness/
├── fcitx5-lotus/
├── kwm/
├── qbittorrent/
├── river/
└── shg/
```

Each directory contains a default.nix. See the actual [package tree](../packages)
for package-local patches and dependency pins.

- [x] Remove the old flat derivation files after references were updated.
- [x] Preserve the existing package versions, source hashes, and build flags.

## Phase 3 — Move package selection into modules

Created:

```
modules/system/packages.nix
```

- [x] Move the existing system-wide package selections there without intentionally changing the selected package set.
- [x] Keep CLI grouping inside the module for readability.
- [x] Keep custom derivations referenced from the package module.
- [x] Remove the old `PKG-*.nix` and `packages/cli-tools/PKG-*.nix` selection files.

## Phase 4 — Configuration cleanup

- [x] Remove unused package-selection files.
- [x] Keep Home Manager-only selections out of the system package module.
- [x] Keep the NixOS host module focused on composing modules and host-specific settings.

## Phase 5 — Verification

Verified on the package-migration branch head at the time (not a new verification of main):

- [x] Nix formatting passed: Format workflow run #52.
- [x] `nix flake check --all-systems --no-build` passed as part of Evaluate workflow run #51.
- [x] NixOS system derivation evaluation passed in Evaluate workflow run #51.
- [x] NixOS system build passed: NixOS workflow run #60.
- [x] The NixOS build closure included River 0.4.8, KWM 0.3.0, Fcitx5 Lotus 4.0.1, and shg 0.2.6.
- [x] The tracked `hardware-configuration.nix` remained byte-for-byte unchanged during the package-structure migration.

## Future, only when needed

The [flake](../flake.nix) already exports `qbittorrent`, `deepseek-harness`,
`dsh-plugin-installer`, and the opt-in `dns-qemu` test under
`packages.x86_64-linux`. River and KWM are selected by the River desktop module;
other packages are selected by their owning features. Consider exporting more
custom packages only for a concrete consumer. Do not add an overlay or package
framework speculatively.
