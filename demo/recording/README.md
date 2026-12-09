# Recording tools

How the demo videos in `demo/video/` were made, and how to make them again. Linux, with Xvfb, xterm, tmux and ffmpeg, and Claude Code signed in.

1. `Xvfb :99 -screen 0 1920x1080x24 &`, then `./start-term.sh`. This opens xterm on `:99` with tmux windows `claude` and `op`.
2. Prepare the take as in `docs/demo/recording-runbook.md`, section 1 (`demo/new-take /demo/harbor`), with the plugin copy at `/demo/workbook`.
3. `python3 drive.py <out-dir>`. It records the screen with ffmpeg and types each prompt into the real terminal. It waits until Claude Code is idle and writes `events.jsonl`.
4. Set the times in `build.py` from that `events.jsonl`, run `python3 build.py`, then `python3 edit.py clips-A.json A.mp4` (and the same for C).

`drive.py` only sends keystrokes. It doesn't answer for Claude, and it stops if a prompt doesn't start. Claude Code's own dialogs (for example, plugin tips) are dismissed with Escape, and each one is logged.
