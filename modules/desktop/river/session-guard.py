# SPDX-License-Identifier: GPL-3.0-only
#
# Neodots - Watch the River Wayland connection independently of init.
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

import os
import socket


def main():
    display = os.path.join(os.environ["XDG_RUNTIME_DIR"], os.environ["WAYLAND_DISPLAY"])
    with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as wayland:
        wayland.connect(display)
        # Readiness means a real connection, not merely a socket pathname.
        notify = os.environ["NOTIFY_SOCKET"]
        if notify.startswith("@"):
            notify = "\0" + notify[1:]
        with socket.socket(socket.AF_UNIX, socket.SOCK_DGRAM) as notifier:
            notifier.sendto(b"READY=1", notify)
        # A passive Wayland client needs no protocol requests. EOF (or reset)
        # means this specific compositor connection is gone, even if its socket
        # pathname remains or is reused by a new compositor.
        try:
            while wayland.recv(4096):
                pass
        except ConnectionResetError:
            pass


if __name__ == "__main__":
    main()
