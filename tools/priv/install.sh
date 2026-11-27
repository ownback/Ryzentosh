#!/bin/sh
# Install the root helper + a sudoers rule that allows exactly that one script without a password.
# Run as: sudo tools/priv/install.sh <owner-login>        (owner-approved 2026-11-27)
# Remove with: sudo rm /usr/local/libexec/ryzentosh-priv /etc/sudoers.d/ryzentosh
set -eu
[ "$(id -u)" = 0 ] || { echo "run with sudo" >&2; exit 1; }
user="${1:?owner login}"
id "$user" >/dev/null
here="$(cd "$(dirname "$0")" && pwd)"
install -d -o root -g wheel -m 755 /usr/local/libexec
install -o root -g wheel -m 755 "$here/ryzentosh-priv" /usr/local/libexec/ryzentosh-priv
tmp=$(mktemp)
printf '# Ryzentosh: agents may run this one root-owned helper without a password.\n%s ALL=(root) NOPASSWD: /usr/local/libexec/ryzentosh-priv\n' "$user" > "$tmp"
visudo -cf "$tmp" >/dev/null
install -o root -g wheel -m 440 "$tmp" /etc/sudoers.d/ryzentosh
rm -f "$tmp"
touch /var/log/ryzentosh-priv.log && chmod 644 /var/log/ryzentosh-priv.log
shasum -a 256 /usr/local/libexec/ryzentosh-priv
echo "installed"
