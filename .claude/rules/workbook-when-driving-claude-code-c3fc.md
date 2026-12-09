---
paths:
  - "demo/recording/**"
---
<!-- Kept by the workbook plugin; change with `wb`. sha:946f5632a289 -->
# Workbook rule for demo/recording/**

- When driving Claude Code through tmux send-keys, escape a bare ; as \; and switch off Claude Code's plugin recommendations first (lspRecommendationDisabled in ~/.claude.json). Why: Take 1 of the demo lost P04: tmux read ; as a command separator, then a plugin-recommendation dialog swallowed the typed prompt. (Claude, 2026-12-09, `when-driving-claude-code-c3fc`)
