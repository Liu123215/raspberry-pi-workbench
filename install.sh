#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
[[ $EUID != 0 && "$PWD" == "$HOME/pi-workbench" ]] || { echo 'Run as your desktop user in ~/pi-workbench'; exit 1; }
if [[ ${1:-} == --check ]]; then
  systemctl --user is-active pi-workbench
  curl -fsS --max-time 5 http://127.0.0.1:8092/ >/dev/null
  python3 -m unittest discover -s tests -q
  exit
fi
[[ $# == 0 ]] || exit 2
sudo apt-get update
sudo apt-get install -y --no-upgrade python3 iproute2 curl psmisc zenity xdg-user-dirs chromium
sudo sh install-fan-helper.sh
sudo sh install-memory-helper.sh
sudo bash install-system-helper.sh
units="$HOME/.config/systemd/user"
mkdir -p "$units"
if [[ ! -e "$units/pi-workbench.service" ]]; then
cat > "$units/pi-workbench.service" <<'UNIT'
[Unit]
Description=Pi Workbench
After=network.target
[Service]
WorkingDirectory=%h/pi-workbench
ExecStart=/usr/bin/python3 %h/pi-workbench/backend.py
Restart=on-failure
RestartSec=3
[Install]
WantedBy=default.target
UNIT
fi
desk=$(xdg-user-dir DESKTOP)
if [[ -n "$desk" && "$desk" != "$HOME" ]]; then
  mkdir -p "$desk"
  if [[ ! -e "$desk/Pi-Workbench.desktop" ]]; then
    printf '%s\n' '[Desktop Entry]' Type=Application 'Name=Pi Workbench 个人工作台' Icon=preferences-system "Exec=/bin/bash \"$PWD/launch-workbench.sh\"" > "$desk/Pi-Workbench.desktop"
    chmod +x "$desk/Pi-Workbench.desktop"
  fi
fi
systemctl --user daemon-reload
systemctl --user enable --now pi-workbench
curl --retry 10 --retry-connrefused --retry-delay 1 -fsS http://127.0.0.1:8092/ >/dev/null
bash install.sh --check
