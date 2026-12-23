<!--
SPDX-License-Identifier: GPL-3.0-only

Neodots - Deepseek Harness setup documentation.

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
# DeepSeek Harness + ChatGPT SIWC

The primary Home Manager user receives DSH built from the official
`deepseek-ai/deepseek-harness` commit pinned by `deepseek-harness-src`
in `flake.nix` and recorded in `flake.lock`. A routine `nix flake update`
keeps this revision, including when the input is updated by name. The separately locked `dsh-nixpkgs` toolchain provides a newer
Node 24 without changing the system Nixpkgs pin. The guest account does not
receive the package or the SIWC plugin.

To identify the installed snapshot, read `nodes.deepseek-harness-src.locked.rev`
in [`flake.lock`](../flake.lock) and the `version` field in that commit’s
upstream `package.json`. A development commit can declare the same version as a
release candidate without being that release’s tag. The old fork is no longer
a source input.

For a deliberate update, replace the 40-character DSH revision in `flake.nix`
with the reviewed upstream commit, then refresh the lock and dependencies.

```sh
nix flake lock
python3 packages/deepseek-harness/update-deps.py --refresh-security-lock
nix build .#deepseek-harness .#checks.x86_64-linux.dsh-web-boot -L
```

The daily updater and manual workflow dispatch automatically propose updates
only within the currently pinned DSH major/minor series. Cross-series updates
(for example, 0.3.x to 0.4.x) are deferred before the dependency refresh and
build; use a manual PR to review plugin compatibility and update the pins
together. The PR path still runs all host and plugin checks.

For eligible revisions, the updater regenerates the security lock patch and
refreshes the fixed-output store hash. It proposes the
source pin, dependency pins and generated lock patch together only after the
host audit, build, web boot and plugin installation pass. It does not merge or
deploy. Review the dependency graph and upstream changes before merging.

### Temporary downstream security patch

The initial official host audit reported 1 critical, 33 high, 27 moderate and
5 low advisories; all six isolated plugin audits passed. The original Zod
advisory is fixed upstream. `security-overrides.patch` pins the reported fixes
for cross-spawn, MCP SDK/server, Vite, body-parser, happy-dom, ws and tar.
`security-lock.patch` must contain the matching pnpm-generated lock diff;
both patches are applied to the fixed-output dependency fetch and offline build,
and the host audit examines the same patched lock. No advisory is suppressed.
The bootstrap CI generated the committed lock diff and verified the new
store hash (run 48306252151). Lock regeneration applies the reviewed workspace
overrides and resolves with lifecycle scripts disabled. The generated lock
diff must apply without fuzz; an incompatible workspace override, failed
resolution or audit still fails closed. If a generated patch exceeds the CI
handoff limit (120,000 base64 characters), use a manual maintenance PR. Remove
or refresh the overrides through review when upstream incorporates the fixes.
The normal PR path verifies committed pins rather than silently refreshing them.
Run `python3 tests/check-dsh-update.py` for offline regression coverage.
Major-version overrides (tar, happy-dom) need particular compatibility review.
The audit results are specific to their locked graph and the advisory database
at the time of the run; use the latest host audit for the revision under review,
not an older passing run.

The `neodots-dsh-plugins` user service attempts to provision five pinned DSH plugins
into the `web` profile when their installed name/version or declared source differs.
For npm packages it checks the exact saved version; for Git packages it checks the
full commit source. The installer uses the DSH plugin manager, disables npm install
scripts, and checks the resulting package version. It runs independently of the
NixOS rebuild so a network outage cannot fail a system activation.

To provision it again or inspect its failure:

```sh
systemctl --user start neodots-dsh-plugins.service
systemctl --user status neodots-dsh-plugins.service
journalctl --user -u neodots-dsh-plugins.service
```

Start the app with `dsh --profile web`, enable the SIWC bundle if the plugin manager
requires it, and authorize your ChatGPT account through the official OAuth
flow. Do not store ChatGPT tokens or DSH profile state in Git.

## Reproducibility boundary

- **Nix package:** the upstream source and DSH toolchain are pinned in
  `flake.lock`, and `packages/deepseek-harness/deps.json` pins pnpm and the
  fixed-output dependency store hash. Builds and runtime checks must pass
  before accepting a source update.
- **SIWC version:** exactly pinned to `0.9.7`, with a startup check; it
  will not silently switch to npm's `latest` tag.
- **SIWC dependency graph:** **not yet fully reproducible**. The DSH plugin
  manager mutates the Web profile and writes a profile-local pnpm lockfile.
  Because that lockfile and the npm tarball's integrity hash are not tracked
  by this repository, reinstalling a clean profile can select different
  transitive dependencies. Full Nix reproducibility requires packaging the
  plugin as a fixed-output Nix derivation with a verified upstream archive
  hash and an independently locked npm dependency closure, then loading that
  immutable build into the DSH profile.

The plugin itself permits independent/background calls by default. Review
its settings, restrict authorization as appropriate, and never share a DSH
profile containing personal ChatGPT credentials with other users.

## Pinned plugin inventory

| Name | Pin |
| --- | --- |
| dsh-plugin-chatgpt-siwc | npm 0.9.7 |
| @wenaixi/dsh-ponytail | npm 5.6.11 |
| dsh-ghidra | npm 0.11.4 |
| dsh-nix-dev-shell | running-grass/dsh-nix-dev-shell at `90d39a724613d151838faac7972e3a06693df56a` |
| @dsh-lsp-packs/dsh-lsp-java | **Quarantined: not provisioned.** CI still monitors commit `258bb6409c504fa1eed20b6f70d13009522ca0ce`. |
| dsh-github-ci | npm 1.0.0 |

Keep the Ponytail pin in sync between the
[installer](../modules/programs/deepseek-harness.nix) and
[security workflow](../.github/workflows/dsh-plugin-security.yml).
Check `engines.dsh` against the pinned host before changing either version.
Install the exact plugin in a disposable web profile and open its settings;
a successful install alone does not verify the UI. No compatibility exemption
is granted.

The Java LSP package declares an upstream DSH compatibility range below
`0.2.0`. It **has not been validated** with the upstream DSH snapshot. Its build may require an allowed Git dependency
prepare script; the installer deliberately uses `--ignore-scripts` and
does not grant build-script permission automatically. In particular, the
Java LSP plugin also requires `jdtls` and a compatible DSH LSP base.

Git plugin dependencies are identified by exact SHA and subdirectory.
However, like the npm plugins, the resolution of their transitive
dependencies still happens in mutable DSH profile state; this is not a
reproducible Nix derivation.

## Daily security check

[The security workflow](../.github/workflows/dsh-plugin-security.yml) runs daily
at **03:17 UTC** and on manual dispatch or relevant pull requests. Its Actions
are pinned to reviewed commit IDs. It audits fresh dependency resolutions of the
six exact pinned package sources with `npm audit --audit-level=high`, excluding
development dependencies. The isolated plugin audit matches host-provided
peer resolution with `--legacy-peer-deps` and retains optional runtime
dependencies; it is not proof of peer compatibility.
GitHub sources are retrieved by verified commit SHA without invoking their
lifecycle scripts. This is **not** an audit of the installed profile lockfile;
resolved peers can differ from those supplied by the running DSH host.
It reports the known Java compatibility mismatch as a warning, not a failing gate.
Scheduled jobs require the workflow to be on the repository's default branch;
GitHub Actions scheduling can be delayed.

The original [Zod advisory](https://github.com/advisories/GHSA-mrhx-c7xc-m3w5)
was tracked in [issue #12](https://github.com/kaayzouee/neodots/issues/12), now
closed. That does not establish that the host has no other advisories. The
independent blocking `pnpm audit --prod --audit-level high` job audits the
patched lockfile for the pinned source, and the Nix install check rejects
vulnerable Zod versions. A host audit failure is separate from the isolated
plugin audit results.

This is a dependency-advisory check, **not a full malware/security scan**.
It does not exercise runtime code, prove absence of credential exfiltration,
or automatically assess new upstream versions. Findings are visible as
failed GitHub Actions jobs. Do not enable arbitrary build scripts to fix
Git-source installation failures without reviewing them.

The Java LSP package remains excluded after DSH rejected it at runtime. Its
exact-version compatibility exemption is intentionally **not** enabled. Other
plugins, including `dsh-github-ci`, are still provisioned. Do not start a second
web server on a port already used by DSH.

## Offline installer regression check

```sh
python3 tests/check-dsh-installer.py
```

[The check](../tests/check-dsh-installer.py) evaluates the module's installer text
using a stub `writeShellApplication`, then runs it with a mock `dsh` and temporary
`HOME`/`DSH_HOME`. It covers fresh installation, repeat-run idempotence, scoped npm
and Git pins, name/version/source mismatches, missing manifests, and the default
`HOME/.dsh` path. It requires Nix, Python 3, Bash and Node, but no network,
credentials, real profile access, or activation. A pre-evaluated installer text
file can be passed as its sole argument for sandboxed checks.

The tar security upgrade requires a downstream API migration
(`tar-v8-compat.patch`) for upstream skill archives and the plugin market
generator. It uses tar 8's asynchronous entry iterator, preserves strict
parsing, path/type/duplicate checks and byte limits, and does not downgrade
the dependency or disable TypeScript checks. Remove it when upstream
migrates to the fixed tar release.
