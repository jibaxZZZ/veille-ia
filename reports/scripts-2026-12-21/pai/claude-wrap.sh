#!/bin/bash
# cli_path de test : remet un faux endpoint local et une fausse clé (que le provider vide), puis lance le CLI embarqué.
export ANTHROPIC_BASE_URL=http://127.0.0.1:18982 ANTHROPIC_API_KEY=fausse-cle-test
echo "$(date -u +%T) wrapper argv: $*" | cut -c1-600 >> /tmp/veille-work-2026-12-21/pai/logs/wrap.log
exec /tmp/veille-work-2026-12-21/pai/v2.83.0/lib/python3.13/site-packages/claude_agent_sdk/_bundled/claude "$@"
