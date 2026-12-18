<!--
SPDX-License-Identifier: GPL-3.0-only

Neodots - How to test the configuration in QEMU/KVM or VMware Workstation.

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

# Testing Neodots in a virtual machine

Two supported routes. Pick the one that fits.

## 1. QEMU/KVM with `build-vm` (fastest, no installer)

```
nixos-rebuild build-vm --flake .#<hostname>
./result/bin/run-<hostname>-vm
```

`modules/system/vm.nix` defines `virtualisation.vmVariant`, which applies only
to the generated VM:

- SOPS/personal config, `/persist` and Btrfs requirements are switched off.
- The primary user and the configured River user (if enabled) get the initial
  password `neodots`. These passwords are for disposable VMs only.
- 4 GiB RAM, 4 cores, 20 GiB disk.

KVM acceleration is used automatically when `/dev/kvm` exists. Inside VMware
Workstation enable *Virtualize Intel VT-x/EPT or AMD-V/RVI* in the VM settings
for nested KVM; without it QEMU falls back to slow emulation.

## 2. NixOS installed in VMware Workstation Pro

1. Create the VM with **UEFI** firmware, at least 4 GiB RAM, 2+ cores, and
   *Accelerate 3D graphics* enabled.
2. Install NixOS, then generate the hardware scan inside the VM. Copy it to a
   new checkout-local `hosts/nixos/hardware-local.nix` and set
   `hardwareModule = ./hardware-local.nix;` in `hosts/nixos/machine.nix`.
   Stage the scan locally for the Git-backed flake. Never copy the laptop's scan
   or use the synthetic CI fixture for an installed VM.
3. In `hosts/nixos/machine.nix`, update these values within the existing
   `neodots = { ... };` attribute set; preserve the other machine settings:

```nix
vm = {
  enable = true;
  platform = "vmware";   # or "qemu" for virt-manager
};
personal.enable = false;   # no SOPS age key in the VM
persistence.enable = false;
btrfs.enable = false;      # unless the VM has a declared Btrfs root
```

This installs open-vm-tools (or the QEMU guest agent and SPICE agent), sets
`WLR_NO_HARDWARE_CURSORS=1` and `WLR_RENDERER_ALLOW_SOFTWARE=1` for River, and
skips the ASUS-only kernel module.

## Checks that run without a VM

Run repository-wide source checks in a clean checkout of the revision being
reviewed, without staged or tracked machine-local artifacts:

```sh
python3 tests/license-headers.py
python3 tests/repository-policy.py
```

The license checker enumerates files with `git ls-files` and exempts generated
hardware scans named `hardware-configuration.nix`, not `hardware-local.nix`.
A staged local scan without a repository license header can therefore fail
that check. Use a separate clean checkout for these repository checks; keep
the local scan staged in the VM checkout for Git-backed flake evaluation.
Do not commit or publish the local scan merely to satisfy validation.

Evaluate and build the configuration in the appropriate checkout:

```sh
nix flake check --all-systems --no-build --no-write-lock-file
nix build .#checks.x86_64-linux.config-invariants --no-link
```

The [NixOS workflow](../.github/workflows/nixos.yml) builds the synthetic
`nixosConfigurations.ci` system first, then smoke-tests the DSH web profile in
a separate step. The job has a 45-minute limit. Check which step finished
before interpreting a timeout or failure: a successful dependency build is
not a successful system build, and a successful system build is not a DSH
runtime test.

## Automated runtime coverage

With readable and writable /dev/kvm, run the disposable integration tests:

```sh
nix build --no-link \
  .#checks.x86_64-linux.gnome-wayland-vm \
  .#checks.x86_64-linux.river-vm \
  .#checks.x86_64-linux.security-persistence-vm
```

The [Evaluate workflow](../.github/workflows/evaluate.yml) runs these
conditionally; a KVM skip is not a pass. The
[implementation report](audits/FINAL-REPORT.md) records earlier VM results
and cached versus fresh execution. These tests are separate from
`nixos-rebuild build-vm` and do not establish VMware graphics, physical GPU,
or production recovery behavior.

## Remaining manual verification

VMware graphics and the installed-guest experience still need validation on
the target hypervisor. If River shows a black screen, review logs, verify 3D
acceleration and test software-rendering settings in a disposable VM. Do not
treat a graphics workaround as verified merely because the flake evaluates.
