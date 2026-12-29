#!/bin/bash
set -euo pipefail
[[ $EUID == 0 && ${SUDO_USER:-} =~ ^[a-zA-Z_][a-zA-Z0-9_-]*$ && $SUDO_USER != root ]] || exit 2
cd "$(dirname "$0")"
h=/usr/local/libexec/pi-workbench-system
r=/etc/sudoers.d/pi-workbench-system-$SUDO_USER
mkdir -p /usr/local/libexec
for d in /usr/local /usr/local/libexec /etc/sudoers.d; do
  [[ ! -L $d && $(stat -c %u "$d") == 0 && -z $(find "$d" -maxdepth 0 -perm /022) ]] || exit 1
done
umask 077
a=$(mktemp /usr/local/libexec/.wb.XXXXXXXX)
b=$(mktemp /etc/sudoers.d/.wb.XXXXXXXX)
trap 'rm -f -- "$a" "$b"' EXIT
install -m 0755 pi-workbench-system "$a"
for op in refresh preview upgrade reboot poweroff; do
  printf '%s ALL=(root) NOPASSWD: %s %s\n' "$SUDO_USER" "$h" "$op" >> "$b"
done
chmod 0440 "$b"
visudo -cf "$b"
place() {
  if [[ -e $2 || -L $2 ]]; then
    [[ ! -L $2 && -f $2 && $(stat -c %u:%g:%a "$2") == "0:0:$3" ]] && cmp -s "$1" "$2" || { echo "Review existing $2"; exit 1; }
  else
    ln "$1" "$2"
  fi
}
place "$a" "$h" 755
place "$b" "$r" 440
