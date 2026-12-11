#!/bin/bash
# usage: hookcase.sh <version> <modele>
# Hooks PreToolUse, PostToolUse et Stop -> hook.sh ; affiche, pour chaque entrée reçue, l'événement et les champs model / context_window.
D=/tmp/veille-work-2026-12-11/cc; v=$1; m=$2; log=$D/logs/mock-$v-$$.log; : > $log
H=$D/home-$$; P=$D/proj/h-$$; mkdir -p $H/.claude $P
hk='[{"matcher":"*","hooks":[{"type":"command","command":"'$D'/scripts/hook.sh"}]}]'
echo '{"hooks":{"PreToolUse":'$hk',"PostToolUse":'$hk',"Stop":[{"hooks":[{"type":"command","command":"'$D'/scripts/hook.sh"}]}]}}' > $H/.claude/settings.json
python3 -I $D/scripts/mock_tool.py 18992 $log & mp=$!; sleep 1
cd $P; timeout 120 env -i PATH=/opt/node22/bin:/usr/bin:/bin HOME=$H ANTHROPIC_BASE_URL=http://127.0.0.1:18992 ANTHROPIC_API_KEY=fausse-cle-test \
  CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC=1 CLAUDE_CODE_MAX_RETRIES=0 \
  $D/v$v/node_modules/.bin/claude -p --model $m --allowedTools Bash -- 'lance echo' < /dev/null 2>&1 | cut -c1-200
echo "cli_exit=${PIPESTATUS[0]}"; kill $mp; wait $mp 2>/dev/null
echo "--- requetes faux serveur:"; cat $log
echo "--- entrees de hooks:"; python3 -I -c '
import json,sys
for l in open(sys.argv[1]):
    l=l.strip()
    if not l: continue
    d=json.loads(l); print(d.get("hook_event_name"), "model=", json.dumps(d.get("model","<absent>")), "context_window=", json.dumps(d.get("context_window","<absent>")))
' $H/hooks.jsonl 2>&1; rm -rf $H
