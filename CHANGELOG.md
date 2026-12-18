<!--
SPDX-License-Identifier: GPL-3.0-only

Neodots - Changelog of the feat/river-wayland audit changes.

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

# Changelog

Notable changes to Neodots are recorded here. This changelog follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and uses
[Semantic Versioning](https://semver.org/).

The proposed first release is `0.1.0`. Until it is tagged, changes stay under
Unreleased. In the `0.x` series, use patch versions for compatible fixes and
minor versions for new features or breaking configuration changes; call out
any migration steps. Reserve `1.0.0` for a deliberate commitment to a stable
configuration interface.

## Unreleased

### Added

- Install ChatGPT desktop (Codex GUI) for the primary Home Manager user with a
  native Wayland launch path. ([#27])

### Changed

- Build DeepSeek Harness from pinned official upstream commits rather than
  the previous fork. The source updater verifies the dependency audit, build,
  web boot, and pinned plugin installation before proposing an update. ([#18], [#20])

### Removed

- Stop installing PDF4QT. No replacement is installed. ([#30])
- Stop installing qBittorrent and remove its custom package, source pin, and
  scheduled updater. This does not delete existing user data. ([#31])

### Fixed

- Stop the River session’s Quickshell target when the compositor exits,
  without making Quickshell responsible for KWM’s lifetime. ([#19])
- Pin Ponytail 5.6.11 for compatible DeepSeek Harness prereleases. ([#22])

### Security

- Update DeepSeek Harness’s Vite dependency to 8.2.6 for
  [GHSA-p4f5-76q4-ffq7](https://github.com/advisories/GHSA-p4f5-76q4-ffq7).

The [earlier River/Wayland audit changelog][audit] is preserved as a historical
record, not as a release or current setup guide.

[#18]: https://github.com/kaayzouee/neodots/pull/18
[#19]: https://github.com/kaayzouee/neodots/pull/19
[#20]: https://github.com/kaayzouee/neodots/pull/20
[#22]: https://github.com/kaayzouee/neodots/pull/22
[#27]: https://github.com/kaayzouee/neodots/pull/27
[#30]: https://github.com/kaayzouee/neodots/pull/30
[#31]: https://github.com/kaayzouee/neodots/pull/31
[audit]: https://github.com/kaayzouee/neodots/blob/1f7a9a4d1d227fb4be2960c8d6d90be09834340b/CHANGELOG.md
