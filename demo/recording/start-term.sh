#!/bin/bash
# Starts the recording terminal: tmux (windows "claude" and "op") inside a real xterm on display :99.
R=$(dirname "$(readlink -f "$0")")
export LANG=C.UTF-8 LC_ALL=C.UTF-8
tmux -L rec kill-server 2>/dev/null; sleep 1
tmux -L rec new-session -d -s demo -n claude -x 124 -y 30 "bash --rcfile $R/rc.sh"
tmux -L rec set -g status off
tmux -L rec set -g focus-events on
tmux -L rec new-window -d -t demo -n op "bash --rcfile $R/rc.sh"
DISPLAY=:99 nohup xterm -u8 -geometry 124x30+0+0 -fa 'JetBrains Mono' -fs 18 -bg '#16161e' -fg '#e6e6e6' -b 24 -bc \
  -xrm 'XTerm*cursorBlink: false' -T demo -e env LANG=C.UTF-8 LC_ALL=C.UTF-8 tmux -L rec attach -t demo >/dev/null 2>&1 &
sleep 2
