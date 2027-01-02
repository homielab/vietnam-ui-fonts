#!/bin/sh
# Installs or updates the Vietnam UI fonts on macOS and Linux, for the current user, without sudo.
#
#   curl -fsSL https://vui.homielab.com/fonts.sh | sh                          all four
#   curl -fsSL https://vui.homielab.com/fonts.sh | sh -s -- mono               only some: sans, mono, serif, sign
#   curl -fsSL https://vui.homielab.com/fonts.sh | sh -s -- mono-nerd          the Mono with icons, for terminals
#   curl -fsSL https://vui.homielab.com/fonts.sh | sh -s -- --uninstall
#
# Run it again to update. VUI_FONTS_VERSION=1.3.1 picks a version.
set -eu

repo=https://github.com/homielab/vietnam-ui-fonts

fail() {
  echo "error: $*" >&2
  exit 1
}

# Every copy in the user's font folder, also one put there by hand: two versions side by side
# leave it to chance which one an app shows.
remove() {
  [ -d "$root" ] || return 0
  find "$root" -type f \( -name "VietnamUI$1-*.ttf" -o -name "VietnamUI$1\[*.ttf" \) -exec rm -f {} +
}

extract() {
  if command -v unzip >/dev/null; then
    unzip -q "$1" -d "$2"
  elif command -v bsdtar >/dev/null; then
    bsdtar -xf "$1" -C "$2"
  elif command -v python3 >/dev/null; then
    python3 -m zipfile -e "$1" "$2"
  else
    fail "install unzip, then run this again"
  fi
}

main() {
  uninstall=
  families=
  for arg in "$@"; do
    case $arg in
      sans) families="$families Sans" ;;
      mono) families="$families Mono" ;;
      serif) families="$families Serif" ;;
      sign) families="$families Sign" ;;
      mono-nerd) families="$families MonoNF" ;;
      --uninstall) uninstall=1 ;;
      *) fail "unknown option '$arg'; use sans, mono, serif, sign, mono-nerd or --uninstall" ;;
    esac
  done
  every=
  if [ -z "$families" ]; then
    every=1
    families="Sans Mono Serif Sign${uninstall:+ MonoNF}"
  fi

  case $(uname -s) in
    Darwin)
      root="$HOME/Library/Fonts"
      target=$root
      ;;
    Linux)
      root="${XDG_DATA_HOME:-$HOME/.local/share}/fonts"
      target="$root/vietnam-ui"
      ;;
    *) fail "this script is for macOS and Linux; on Windows use fonts.ps1" ;;
  esac

  if [ -n "$uninstall" ]; then
    for family in $families; do
      remove "$family"
      echo "Removed Vietnam UI $family"
    done
  else
    command -v curl >/dev/null || fail "install curl, then run this again"
    version=${VUI_FONTS_VERSION:-}
    if [ -z "$version" ]; then
      # The address of the latest release ends in its tag; the API would limit requests
      latest=$(curl -fsSL -o /dev/null -w '%{url_effective}' "$repo/releases/latest")
      version=${latest##*/v}
    fi
    case $version in
      [0-9]*.[0-9]*.[0-9]*) ;;
      *) fail "could not find the latest version at $repo/releases" ;;
    esac

    # Nothing was named, and the Sign came with 1.5.0: an older version has no file of it
    case $every:$version in
      1:1.[0-4].*) families="Sans Mono Serif" ;;
    esac

    tmp=$(mktemp -d)
    trap 'rm -rf "$tmp"' EXIT
    trap 'exit 1' HUP INT TERM

    # Download everything first, so a broken connection leaves the old fonts in place
    for family in $families; do
      echo "Downloading Vietnam UI $family $version"
      curl -fsSL -o "$tmp/$family.zip" "$repo/releases/download/v$version/VietnamUI$family-$version.zip"
      extract "$tmp/$family.zip" "$tmp"
      [ -f "$tmp/VietnamUI$family-$version/static/VietnamUI$family-Regular.ttf" ] || fail "no fonts in VietnamUI$family-$version.zip"
    done
    mkdir -p "$target"
    for family in $families; do
      remove "$family"
      cp "$tmp/VietnamUI$family-$version/static/"*.ttf "$target/"
    done
    echo "Installed in $target"
  fi

  if [ "$(uname -s)" = Linux ] && command -v fc-cache >/dev/null; then
    fc-cache -f "$root" || true
  fi
  echo "Restart open apps to see the change."
}

# Called last, so a download cut short runs nothing
main "$@"
