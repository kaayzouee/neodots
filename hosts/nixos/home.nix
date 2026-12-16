# SPDX-License-Identifier: GPL-3.0-only
#
# Neodots - Home Manager configuration for the primary user.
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
  config,
  lib,
  neodots,
  pkgs,
  spicetify-nix,
  ...
}:

let
  spicePkgs = spicetify-nix.legacyPackages.${pkgs.stdenv.hostPlatform.system};
in
{
  home.stateVersion = "26.11";

  catppuccin = {
    enable = true;
    flavor = "mocha";
    accent = "mauve";
  };

  programs.gnome-shell = {
    enable = true;
    extensions = [
      {
        package = pkgs.gnomeExtensions.kimpanel;
      }
    ];
  };

  imports = [
    ../../modules/theming/cursor.nix
    ../../modules/theming/wallpaper.nix
    ../../modules/programs/waterfox.nix
    ../../modules/programs/alacritty.nix
    ../../modules/programs/tmux.nix
    ../../modules/programs/nano.nix
    ../../modules/programs/fastfetch.nix
    ../../modules/programs/deepseek-harness.nix
  ]
  ++ lib.optional neodots.personal.enable ../../modules/personal/git.nix;

  home.username = neodots.username;
  home.homeDirectory = neodots.homeDirectory;

  sops.age = lib.mkIf neodots.personal.enable {
    keyFile = "${config.home.homeDirectory}/.config/sops/age/keys.txt";
    # A new key cannot decrypt secrets encrypted only for a lost old key.
    generateKey = false;
  };

  systemd.user.services.sops-nix.Service.ExecStartPre = lib.mkIf neodots.personal.enable (
    let
      checker = pkgs.writeShellApplication {
        name = "check-sops-age-key";
        runtimeInputs = [ pkgs.coreutils ];
        text = builtins.readFile ../../modules/personal/check-age-key.sh;
      };
    in
    "${checker}/bin/check-sops-age-key ${lib.escapeShellArg config.sops.age.keyFile}"
  );

  programs.home-manager.enable = true;

  # The Nixpkgs launcher uses native Wayland when NIXOS_OZONE_WL is set.
  home.packages = [ pkgs.chatgpt ];

  # Spicetify-Nix wraps the official Nixpkgs Spotify package. Force native
  # Wayland instead of relying only on NIXOS_OZONE_WL in the session.
  programs.spicetify = {
    enable = true;
    spotifyPackage = pkgs.spotify;
    wayland = true;

    enabledExtensions = with spicePkgs.extensions; [
      adblockify
      hidePodcasts
      shuffle
    ];

    theme = spicePkgs.themes.catppuccin;
    colorScheme = "mocha";
  };

  programs.direnv = {
    enable = true;
    nix-direnv.enable = true;
    silent = true; # optional: less noise on `cd`
  };
  programs.fish = {
    enable = true;

    # Fish 4.8+ no longer ships the script Home Manager uses to generate
    # completions from man pages. Vendor and built-in completions still work.
    generateCompletions = false;

    interactiveShellInit = ''
      set -g fish_greeting 'Hello, world! ♡'

      if not set -q TMUX
        exec tmux new-session -A -s main
      end
    '';

    plugins = [
      {
        name = "bass";
        src = pkgs.fishPlugins.bass;
      }
    ];
  };

  # GNOME keyboard shortcuts and input source are managed declaratively.
  dconf.settings = {
    "org/gnome/desktop/input-sources" = {
      sources = [
        (lib.hm.gvariant.mkTuple [
          "xkb"
          "us"
        ])
      ];
      xkb-options = [ ];
    };

    "org/gnome/settings-daemon/plugins/media-keys" = {
      custom-keybindings = [
        "/org/gnome/settings-daemon/plugins/media-keys/custom-keybindings/custom0/"
        "/org/gnome/settings-daemon/plugins/media-keys/custom-keybindings/custom1/"
      ];
    };

    "org/gnome/settings-daemon/plugins/media-keys/custom-keybindings/custom0" = {
      name = "Terminal";
      command = "alacritty";
      binding = "<Control><Alt>t";
    };

    "org/gnome/settings-daemon/plugins/media-keys/custom-keybindings/custom1" = {
      name = "File Manager";
      command = "thunar";
      binding = "<Control><Shift>t";
    };
  };

  xdg.mimeApps = {
    enable = true;

    defaultApplications = {
      "text/html" = "waterfox.desktop";
      "text/xml" = "waterfox.desktop";
      "application/xhtml+xml" = "waterfox.desktop";

      "x-scheme-handler/http" = "waterfox.desktop";
      "x-scheme-handler/https" = "waterfox.desktop";
      "x-scheme-handler/about" = "waterfox.desktop";
      "x-scheme-handler/unknown" = "waterfox.desktop";
    };
  };
}
