#!/bin/sh
# Install the root helper + a sudoers rule that allows exactly that one script without a password.
# Run as: sudo tools/priv/install.sh <login> <expected-sha256-of-ryzentosh-priv>     (owner-approved 2026-11-27)
# The expected hash comes from the reviewed commit (`shasum -a 256 tools/priv/ryzentosh-priv` at the merged head).
# It covers the helper only: this script itself runs as root, so run both from a clean checkout of the merged head
# (not from an agent-writable working tree).
# Remove with: sudo rm /usr/local/libexec/ryzentosh-priv /etc/sudoers.d/ryzentosh
set -eu
PATH=/usr/bin:/bin:/usr/sbin:/sbin
[ "$(id -u)" = 0 ] || { echo "run with sudo" >&2; exit 1; }
user="${1:?login}"; want="${2:?expected sha256 of ryzentosh-priv}"
id "$user" >/dev/null
here="$(cd "$(dirname "$0")" && pwd)"
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
cp "$here/ryzentosh-priv" "$tmp/ryzentosh-priv"
got=$(shasum -a 256 "$tmp/ryzentosh-priv" | cut -d' ' -f1)
[ "$got" = "$want" ] || { echo "refusing: ryzentosh-priv sha256 is $got, expected $want" >&2; exit 65; }
# Every directory on the path to the helper must be root-owned and not writable by group or others.
for d in /usr /usr/local /usr/local/libexec; do
  [ -d "$d" ] || install -d -o root -g wheel -m 755 "$d"
  owner=$(stat -f %u "$d"); perm=$(stat -f %Lp "$d")
  [ "$owner" = 0 ] || { echo "refusing: $d is not owned by root" >&2; exit 65; }
  case "$perm" in *[2367]?|*?[2367]) echo "refusing: $d is writable by group or others ($perm)" >&2; exit 65;; esac
done
install -o root -g wheel -m 755 "$tmp/ryzentosh-priv" /usr/local/libexec/ryzentosh-priv
printf '# Ryzentosh: agents may run this one root-owned helper without a password.\n%s ALL=(root) NOPASSWD: /usr/local/libexec/ryzentosh-priv\n' "$user" > "$tmp/sudoers"
visudo -cf "$tmp/sudoers" >/dev/null
install -o root -g wheel -m 440 "$tmp/sudoers" /etc/sudoers.d/ryzentosh
touch /var/log/ryzentosh-priv.log && chown root:wheel /var/log/ryzentosh-priv.log && chmod 644 /var/log/ryzentosh-priv.log
shasum -a 256 /usr/local/libexec/ryzentosh-priv
echo "installed"
