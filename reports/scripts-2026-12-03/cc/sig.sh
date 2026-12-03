#!/bin/bash
# usage: sig.sh <version> <signal>
# faux serveur en mode bash ; claude -p lance « sleep 40 » via Bash ; signal envoyé au processus claude après 8 s.
# Affiche : code de sortie de claude, hooks Interrupt reçus, tool_result de la commande dans le transcript.
D=/tmp/veille-work-2026-12-03/cc; v=$1; s=$2; log=$D/logs/mock-$v-$s.log; : > $log
rm -rf $D/home-$v-$s; mkdir -p $D/home-$v-$s/.claude $D/proj; : > $D/logs/hook-$v-$s.jsonl
cat > $D/home-$v-$s/.claude/settings.json <<J
{"hooks":{"Interrupt":[{"hooks":[{"type":"command","command":"HOOKV=$v-$s $D/scripts/hook.sh"}]}],
 "Stop":[{"hooks":[{"type":"command","command":"HOOKV=$v-$s-stop $D/scripts/hook.sh"}]}]}}
J
python3 -I $D/scripts/mock_api.py 18943 $log bash & mp=$!; sleep 1
cd $D/proj
env -i PATH=/opt/node22/bin:/usr/bin:/bin HOME=$D/home-$v-$s ANTHROPIC_BASE_URL=http://127.0.0.1:18943 ANTHROPIC_API_KEY=fausse-cle-test \
  CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC=1 CLAUDE_CODE_MAX_RETRIES=0 \
  $D/v$v/node_modules/.bin/claude -p 'lance la commande' --allowedTools Bash < /dev/null > $D/logs/out-$v-$s.txt 2>&1 & cp=$!
sleep 8; echo "signal $s -> claude (pid suivi)"; kill -$s $cp
for i in $(seq 1 30); do kill -0 $cp 2>/dev/null || break; sleep 1; done
wait $cp; echo "cli_exit=$?  (arrêt après ${i}s)"; kill $mp
echo "--- sortie claude :"; head -5 $D/logs/out-$v-$s.txt
echo "--- requêtes au faux serveur :"; sed 's/^/  /' $log
echo "--- hooks reçus (Interrupt / Stop) :"; cat $D/logs/hook-$v-$s.jsonl $D/logs/hook-$v-$s-stop.jsonl 2>/dev/null | grep -v '^$' | python3 -c "
import sys,json
for l in sys.stdin:
  d=json.loads(l); d.pop('session_id',None); d.pop('transcript_path',None); d.pop('cwd',None); print('  ',json.dumps(d,ensure_ascii=False)[:300])"
echo "--- transcript : blocs tool_result / sleep"
t=$(find $D/home-$v-$s/.claude/projects -name '*.jsonl' | head -1); echo "  fichiers transcript : $(find $D/home-$v-$s/.claude/projects -name '*.jsonl' | wc -l)"
[ -n "$t" ] && python3 -c "
import json,sys
for l in open(sys.argv[1]):
  d=json.loads(l); m=d.get('message') or {}
  c=m.get('content') if isinstance(m,dict) else None
  if isinstance(c,list):
    for b in c:
      if isinstance(b,dict) and b.get('type') in ('tool_use','tool_result'): print('  ',d.get('type'),b.get('type'),json.dumps(b.get('content',b.get('input')),ensure_ascii=False)[:200])
  elif d.get('type') in ('user','assistant'): print('  ',d.get('type'),'texte',json.dumps(c,ensure_ascii=False)[:120])
" "$t"
