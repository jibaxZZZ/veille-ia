#!/bin/bash
# usage: [OPT_OUT=1] [PMODE=default] cli.sh <version_sdk> ; binaire claude embarqué par le SDK, -p --permission-mode ${PMODE:-auto}, faux endpoint 18992.
D=/tmp/veille-work-2026-12-07/sdk; v=$1; log=$D/logs/mockcli-$v-$$.log; : > $log
H=$D/home-$$; P=$D/proj/c-$$; mkdir -p $H $P
python3 -I $D/scripts/mock_api.py 18992 $log 500 & mp=$!; sleep 1
cd $P; timeout 120 env -i PATH=/opt/node22/bin:/usr/bin:/bin HOME=$H ANTHROPIC_BASE_URL=http://127.0.0.1:18992 ANTHROPIC_API_KEY=fausse-cle-test \
  CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC=1 CLAUDE_CODE_MAX_RETRIES=0 ${OPT_OUT:+CLAUDE_CODE_DISABLE_UNCHECKED_ACTIONS_ERROR=$OPT_OUT} \
  $D/v$v/node_modules/@anthropic-ai/claude-agent-sdk-linux-x64/claude -p --permission-mode ${PMODE:-auto} --model claude-opus-4-8 --output-format json "cree le fichier" < /dev/null 2>$D/logs/stderr-$v-$$.txt \
  | python3 -I -c "import sys,json;t=sys.stdin.read();
try:
  r=json.loads(t);print('is_error=',r.get('is_error'),'| result=',str(r.get('result'))[:200],'| denials=',json.dumps(r.get('permission_denials'))[:250])
except Exception: print(t[:600])"
echo "cli_exit=${PIPESTATUS[0]}"; echo "stderr (1re ligne, 120 car.): $(head -1 $D/logs/stderr-$v-$$.txt | cut -c1-120)"; kill $mp; wait $mp 2>/dev/null; rm -rf $H
