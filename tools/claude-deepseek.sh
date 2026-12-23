#!/usr/bin/env bash
# claude-deepseek.sh — opens Claude Code on a DeepSeek model, for this one process only
# (docs/deepseek.md). Your normal `claude` keeps using Claude.
#   export DEEPSEEK_API_KEY=...        # once, in your own terminal; never in the repo or a chat
#   bash tools/claude-deepseek.sh [any claude arguments]
# Settings follow https://api-docs.deepseek.com/quick_start/agent_integrations/claude_code/ .
# Every role runs on deepseek-flash: it reads pictures, which the reviewer, the approver and A10 need
# (deepseek-v4-pro does not). DEEPSEEK_EFFORT=max thinks longer and costs more; the default is high.
set -euo pipefail
: "${DEEPSEEK_API_KEY:?Chưa có DEEPSEEK_API_KEY trong terminal này (docs/deepseek.md)}"
command -v claude >/dev/null || { echo "Chưa cài Claude Code: npm install -g @anthropic-ai/claude-code" >&2; exit 1; }
cd "$(dirname "$0")/.."
unset ANTHROPIC_API_KEY
export ANTHROPIC_BASE_URL=https://api.deepseek.com/anthropic
export ANTHROPIC_AUTH_TOKEN=$DEEPSEEK_API_KEY
export ANTHROPIC_MODEL='deepseek-flash[1m]'
export ANTHROPIC_DEFAULT_OPUS_MODEL='deepseek-flash[1m]'
export ANTHROPIC_DEFAULT_SONNET_MODEL='deepseek-flash[1m]'
export ANTHROPIC_DEFAULT_HAIKU_MODEL=deepseek-flash
export CLAUDE_CODE_SUBAGENT_MODEL=deepseek-flash
export CLAUDE_CODE_EFFORT_LEVEL=${DEEPSEEK_EFFORT:-high}
export CLAUDE_CODE_AUTO_COMPACT_WINDOW=786432
exec claude "$@"
