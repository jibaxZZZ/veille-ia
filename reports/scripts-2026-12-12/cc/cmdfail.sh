#!/bin/bash
# usage: cmdfail.sh <version> <commande> <format> ; projet avec .claude/commands/casse.md (!`ls ./absent-veille`, dans le projet) et ok.md (!`echo bonjour`),
# claude -p "<commande>" contre un faux /v1/messages local (port 18994) ; affiche sortie, code de sortie, requêtes reçues.
W=/tmp/veille-work-2026-12-12/cc; v=$1; H=$W/home-cmd-$$; P=$W/proj/cmd; mkdir -p $H $P/.claude/commands; log=$W/logs/mock-cmd-$$.log; : > $log
printf -- '---\nallowed-tools: Bash(ls:*)\ndescription: casse\n---\nVoici: !`ls ./absent-veille`\n' > $P/.claude/commands/casse.md
printf -- '---\nallowed-tools: Bash(echo:*)\ndescription: ok\n---\nVoici: !`echo bonjour`\n' > $P/.claude/commands/ok.md
python3 -I $W/scripts/mock_tool.py 18994 $log & mp=$!; sleep 1; cd $P
timeout 120 env -i PATH=/opt/node22/bin:/usr/bin:/bin HOME=$H ANTHROPIC_BASE_URL=http://127.0.0.1:18994 ANTHROPIC_API_KEY=fausse-cle-test CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC=1 \
  $W/v$v/node_modules/.bin/claude -p "$2" --output-format $3 </dev/null 2>&1 | cut -c1-${CUT:-300} | head -12
echo "cli_exit=${PIPESTATUS[0]}"; kill $mp; wait $mp 2>/dev/null; echo "--- requetes faux serveur: $(wc -l < $log)"; rm -rf $H
