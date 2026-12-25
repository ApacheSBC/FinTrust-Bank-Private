#!/usr/bin/env bash
# Checksum-pinned upstream Linux x86_64 release.
set -euo pipefail
tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT
curl --fail --silent --show-error --location --retry 3 https://github.com/gitleaks/gitleaks/releases/download/v8.30.1/gitleaks_8.30.1_linux_x64.tar.gz -o "$tmp/release.tar.gz"
printf '%s  %s\n' 551f6fc83ea457d62a0d98237cbad105af8d557003051f41f3e7ca7b3f2470eb "$tmp/release.tar.gz" | sha256sum --check
tar -xzf "$tmp/release.tar.gz" -C "$tmp" gitleaks
mkdir -p "$HOME/.local/bin"
install -m 0755 "$tmp/gitleaks" "$HOME/.local/bin/gitleaks"
printf '%s\n' "$HOME/.local/bin" >> "$GITHUB_PATH"
"$HOME/.local/bin/gitleaks" --version
