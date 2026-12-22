<!--
SPDX-License-Identifier: GPL-3.0-only

Neodots - Rolling highlights of notable configuration changes.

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

# Major Changes

Significant Neodots changes from roughly the last two months, newest first.

Add a dated entry when a change affects how you use, rebuild, or recover the system.
Prune older entries when they stop being useful. Keep lasting setup and migration
instructions in the README or relevant guide. Routine updates stay in Git history;
no release versions or tags are required.

## 2026-12-22

- Patched DeepSeek Harness dependencies http-cache-semantics 4.3.0 and
  parse5 8.1.1 for [GHSA-f27v-pv5m-c5g6](https://github.com/advisories/GHSA-f27v-pv5m-c5g6)
  and [GHSA-wp8c-jm64-5g84](https://github.com/advisories/GHSA-wp8c-jm64-5g84).

## 2026-12-18

- Retired River, KWM, Quickshell, and their dedicated CI checks. GNOME on Wayland
  is the only desktop. Before switching, see [Moving from River to GNOME](README.md#moving-from-river-to-gnome).
  ([#34](https://github.com/kaayzouee/neodots/pull/34))
- Removed PDF4QT and qBittorrent from the installed packages, along with the
  custom qBittorrent package and updater. Existing user data is not deleted.
  ([#30](https://github.com/kaayzouee/neodots/pull/30), [#31](https://github.com/kaayzouee/neodots/pull/31))
- Patched DeepSeek Harness's Vite dependency to 8.2.6 for
  [GHSA-p4f5-76q4-ffq7](https://github.com/advisories/GHSA-p4f5-76q4-ffq7).
  ([#32](https://github.com/kaayzouee/neodots/pull/32))

## 2026-12-16

- Added ChatGPT desktop (Codex GUI) for the primary Home Manager user with a
  native Wayland launch path. ([#27](https://github.com/kaayzouee/neodots/pull/27))

## 2026-12-10

- Switched DeepSeek Harness from a fork to pinned official upstream commits.
  The updater checks dependencies, builds and boots the web profile, and tests
  pinned plugin installation before proposing an update.
  ([#18](https://github.com/kaayzouee/neodots/pull/18))

[Previous changelog](https://github.com/kaayzouee/neodots/blob/071ccbe7e5d33e5ee0844237d1403179741f8f28/CHANGELOG.md)
