# SPDX-License-Identifier: GPL-3.0-only
#
# Neodots - Build qBittorrent from the locked upstream source.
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

{
  qbittorrent,
  qbittorrent-src,
}:

qbittorrent.overrideAttrs (oldAttrs: {
  version = "unstable-${qbittorrent-src.shortRev}";
  src = qbittorrent-src.outPath;

  preferLocalBuild = true;
  allowSubstitutes = false;

  meta = oldAttrs.meta // {
    changelog = "https://github.com/qbittorrent/qBittorrent/commit/${qbittorrent-src.rev}";
  };
})
