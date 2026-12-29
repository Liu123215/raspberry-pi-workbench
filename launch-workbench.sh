#!/bin/bash
set -eu
systemctl --user start pi-workbench
for round in $(seq 1 24); do
  if curl --max-time 1 -fsS http://127.0.0.1:8092/ >/dev/null 2>&1; then
    chromium http://127.0.0.1:8092/ >/dev/null 2>&1 &
    if zenity --question --title="树莓派个人工作台" --text="首次连接需要工作台访问码。是否在本机显示？请勿分享访问码。" --ok-label="显示访问码" --cancel-label="已登录"; then
      zenity --text-info --title="工作台访问码 · 复制后关闭" --width=540 --height=150 < "$HOME/.local/share/pi-workbench/access-token"
    fi
    exit 0
  fi
  sleep 0.35
done
zenity --error --text="工作台暂时无法访问。"
