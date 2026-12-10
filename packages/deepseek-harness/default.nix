# SPDX-License-Identifier: GPL-3.0-only
#
# Neodots - Build the official upstream DeepSeek Harness source.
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
#
# Adapted from nixpkgs a464ea5962981fe9cea53ad9b046dc2d612d8c12.

{
  lib,
  stdenv,
  curl,
  bubblewrap,
  cmake,
  git,
  pkg-config,
  python3,
  deepseek-harness-src,
  fetchPnpmDeps,
  makeBinaryWrapper,
  nodejs_24,
  pnpm_11,
  pnpmBuildHook,
  pnpmConfigHook,
  runCommand,
}:

let
  deps = builtins.fromJSON (builtins.readFile ./deps.json);
  manifest = builtins.fromJSON (builtins.readFile "${deepseek-harness-src}/package.json");
  # Both the fetcher and the offline build must consume the same patched lock.
  securityPatches = [
    ./security-overrides.patch
    ./security-lock.patch
  ];
  pnpm = pnpm_11.override {
    version = deps.pnpmVersion;
    hash = deps.pnpmIntegrity;
    nodejs-slim = nodejs_24;
  };
in
stdenv.mkDerivation (finalAttrs: {
  pname = "deepseek-harness";
  version = "${manifest.version}-unstable-${deepseek-harness-src.shortRev}";

  preferLocalBuild = true;
  allowSubstitutes = false;

  strictDeps = true;
  __structuredAttrs = true;

  # CMake is available for native dependencies, not the root pnpm workspace.
  # Keep the regular configure phase so pnpmConfigHook runs in the source root.
  dontUseCmakeConfigure = true;

  src = deepseek-harness-src.outPath;

  # internalModules() calls node-addon-require-builtin unconditionally, but
  # its binary scan does not recognize toolchain-built Node
  # (Unsupported/no-getter), breaking every `dsh --profile …` boot. Prefer a
  # plain require under --expose-internals (which the wrapper below passes).
  patches = securityPatches ++ [
    ./expose-internals-profile-resolution.patch
    ./tar-v8-compat.patch
  ];

  pnpmDeps = fetchPnpmDeps {
    inherit (finalAttrs) pname version src;
    inherit pnpm;
    patches = securityPatches;
    fetcherVersion = 5;
    hash = deps.pnpmDepsHash;
  };

  nativeBuildInputs = [
    nodejs_24
    pnpmConfigHook
    pnpmBuildHook
    pnpm
    makeBinaryWrapper
    cmake
    git
    pkg-config
    python3
  ];

  env = {
    DSH_CLIENT_COMMIT_HASH = deepseek-harness-src.rev;
    npm_config_nodedir = "${nodejs_24}";
    pnpm_config_pm_on_fail = "ignore";
  };

  preBuild = ''
    test "$(node --version)" = "v${nodejs_24.version}"
    test "$(pnpm --version)" = "${deps.pnpmVersion}"
  '';

  buildPhase = ''
    runHook preBuild
    pnpm exec tsx scripts/build.ts --scope artifacts --profile official --stage-dsh-docs
    runHook postBuild
  '';

  installPhase = ''
    runHook preInstall

    mkdir -p $out/libexec/dsh
    cp -r . $out/libexec/dsh/

    # Drop dangling symlinks from optional cross-platform packages.
    find $out/libexec/dsh/node_modules/.pnpm -type l ! -exec test -e {} \; -delete

    # Mirror workspace packages to the root node_modules so the loader's bare import() resolves.
    shopt -s nullglob
    store_scopes=("$out/libexec/dsh/node_modules/.pnpm/node_modules/"@*/)
    for scope in "''${store_scopes[@]}"; do
      scope_name=$(basename "$scope")
      mkdir -p "$out/libexec/dsh/node_modules/$scope_name"
      for pkg in "$scope"*; do
        # -n: do not dereference an existing symlink-to-dir
        ln -sfn "../.pnpm/node_modules/$scope_name/$(basename "$pkg")" \
          "$out/libexec/dsh/node_modules/$scope_name/$(basename "$pkg")"
      done
    done

    # --expose-internals is required by the HMR service and the loader's internal module loader
    makeBinaryWrapper ${nodejs_24}/bin/node $out/bin/dsh \
      --prefix PATH : ${
        lib.makeBinPath [
          pnpm
          bubblewrap
        ]
      } \
      --add-flags "--expose-internals $out/libexec/dsh/apps/cli/lib/bin.js"

    runHook postInstall
  '';

  doInstallCheck = true;
  installCheckPhase = ''
    export HOME=$TMPDIR
    $out/bin/dsh --version

    # Reject stale Zod copies in the installed pnpm dependency closure.
    node - "$out/libexec/dsh/node_modules/.pnpm" <<'NODE'
    const fs = require('node:fs');
    const names = fs.readdirSync(process.argv[2]).filter(name => /^zod@/.test(name));
    const safe = name => {
      const m = /^zod@(\d+)\.(\d+)\.(\d+)$/.exec(name);
      if (!m) return false;
      const [major, minor, patch] = m.slice(1).map(Number);
      return major > 4 || (major === 4 && (minor > 6 || (minor === 6 && patch >= 6)));
    };
    if (names.length === 0 || !names.every(safe)) {
      throw new Error('missing or vulnerable Zod versions: ' + names.join(', '));
    }
    NODE
  '';

  passthru = {
    nodeTool = nodejs_24;
    pnpmTool = pnpm;
    tests = {
      web-boot =
        runCommand "deepseek-harness-web-boot"
          {
            nativeBuildInputs = [
              curl
              finalAttrs.finalPackage
            ];
          }
          ''
            export HOME=$TMPDIR
            dsh --profile web --no-open --port 0 >server.log 2>&1 &
            pid=$!
            trap 'kill $pid 2>/dev/null || true' EXIT
            for i in $(seq 1 30); do
              if launch_url=$(grep -o 'http://127.0.0.1:[0-9]\+/?token=[^[:space:]]*' server.log); then
                break
              fi
              sleep 1
            done
            if [ -z "''${launch_url:-}" ]; then
              echo "dsh web profile failed to print the authenticated launch URL" >&2
              cat server.log >&2
              exit 1
            fi
            curl --fail --silent --show-error --location -c cookies.txt "$launch_url" -o page.html
            grep -qi '<!doctype html>' page.html
            touch $out
          '';
    };
  };

  meta = {
    description = "AI agent harness with a plugin-based architecture";
    longDescription = ''
      DeepSeek Harness (dsh) is a self-hosted AI agent harness built around a
      plugin architecture — "Everything is a Plugin". It ships a CLI and a web
      UI and is extended through workspace plugins.
    '';
    homepage = "https://github.com/deepseek-ai/deepseek-harness";
    license = lib.licenses.mit;
    mainProgram = "dsh";
    platforms = [ "x86_64-linux" ];
    maintainers = [ ];
  };
})
