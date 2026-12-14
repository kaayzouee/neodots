<!--
SPDX-License-Identifier: GPL-3.0-only

Neodots - How to migrate the NixOS root from ext4 to Btrfs.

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

# Migrating the NixOS root from ext4 to Btrfs

## Scope and current status

The owner's machine already uses Btrfs and enables it in
[hosts/nixos/machine.nix](../hosts/nixos/machine.nix). No migration is required
for that machine merely to adopt this repository.

This is planning guidance for an owner-approved root-filesystem migration, not
a disk-layout recipe or installer. Identify the actual root, ESP, other operating
systems, encryption layers, and backup devices on the target machine. Partition
numbers and old filesystem UUIDs are not portable; never reuse the owner's
hardware scan or the synthetic CI fixture. Keep the ESP and other operating
systems untouched unless a separate, reviewed storage plan requires changes.

## What Btrfs does and does not provide

Btrfs supports checksums, transparent compression, scrub and snapshots. The
[system module](../modules/system/btrfs.nix) tunes declared Btrfs mount points
and enables scrub; it does not create a snapshot schedule, automatic rollback,
root reset or external backup. It cannot establish the cause of the historical
"Find NixOS closure" boot failure.

## Before any migration

- Make and verify an independent backup of personal files, application state,
  configuration, and any necessary boot/recovery data. Follow
  [SOPS recovery](security/SOPS-RECOVERY.md) for the authorized age identity;
  other private keys and credentials also need their own backups.
- Verify the physical device, mount topology and encryption before any disk
  operation. Have trusted recovery media and a tested restore procedure.
- Test the intended layout on a disposable VM. Do not enable persistence or
  change the ESP merely to make evaluation pass.

## Migration options (owner decision)

A fresh Btrfs filesystem and restore is destructive to the selected filesystem.
An offline ext4-to-Btrfs conversion using btrfs-convert is also a storage
operation that needs a full verified backup, an unmounted supported source
filesystem, and recovery planning. Neither is performed by Neodots. Consult the
[Btrfs documentation](https://btrfs.readthedocs.io/) and the
[NixOS manual](https://nixos.org/manual/nixos/stable/) for the actual target
layout and procedure. Do not run old formatting commands based on historical
partition identifiers.

## Select and validate the new hardware configuration

After the intended Btrfs filesystems are mounted on the target, generate a new
hardware scan (use the appropriate target root when in recovery media).
Keep the original scan backed up and copy the new one into a new
`hosts/nixos/hardware-local.nix` in the checkout. Do not overwrite the
repository's tracked owner scan or the test fixture.

In the existing attribute set in `hosts/nixos/machine.nix`, select the new
scan and enable Btrfs **before** building or installing the new generation:

Set the top-level hardware selection:

```nix
hardwareModule = ./hardware-local.nix;
```

Inside the existing `neodots = { ... };` block, update its `btrfs` attribute
(rather than adding a second `neodots` definition):

```nix
btrfs = {
  enable = true;
  mountPoints = [ "/" ];
};
```

Add other mount points only if they are actually declared as Btrfs in the
selected hardware module. Preserve the rest of the machine settings, review
stateVersion and account recovery, and leave personal configuration/persistence
disabled unless their independent requirements are satisfied.

Stage the new hardware file locally for the Git-backed flake, then follow
the [README manual setup](../README.md#safe-manual-setup) to evaluate and build
without activation. Review the generated filesystem and boot configuration
before deliberately installing or activating it. Evaluation rejects non-Btrfs
mounts selected for tuning but cannot verify physical storage or guarantee a
successful boot. Verify mounts, compression, boot and recovery after activation.
