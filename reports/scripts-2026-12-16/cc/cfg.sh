#!/bin/bash
# usage: cfg.sh <version> : 2 runs -p pour créer ~/.claude.json et ses sauvegardes, puis on l'abîme et on relance sans/avec CLAUDE_CODE_RESTORE_CONFIG_FROM_BACKUP=1
D=/tmp/veille-work-2026-12-16/cc; v=$1; log=$D/logs/mock-cfg-$v-$$.log; : > $log
H=$D/home-cfg-$$; P=$D/proj/cfg-$$; mkdir -p $H $P
python3 -I $D/scripts/mock_api.py 18981 $log & mp=$!; sleep 1
cl() { (cd $P; timeout 120 env -i "$@" PATH=/opt/node22/bin:/usr/bin:/bin HOME=$H ANTHROPIC_BASE_URL=http://127.0.0.1:18981 ANTHROPIC_API_KEY=fausse-cle-test \
  CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC=1 CLAUDE_CODE_MAX_RETRIES=0 $D/v$v/node_modules/.bin/claude -p salut --output-format text < /dev/null 2>&1 | head -6 | cut -c1-250; echo "cli_exit=${PIPESTATUS[0]}"); }
echo "== run 1"; cl X=1; echo "== run 2"; cl X=1
echo "== fichiers config:"; (cd $H; find . -name '.claude.json*' -o -path '*backups*' -type f | sort | head; wc -c .claude.json)
printf '{"numStartups": 3, "abime' > $H/.claude.json; echo "== ~/.claude.json abime ($(wc -c < $H/.claude.json) o)"
echo "== run 3 sans variable"; cl X=1; echo "json valide apres run 3: $(python3 -c "import json,sys;json.load(open(sys.argv[1]));print('oui')" $H/.claude.json 2>/dev/null || echo non)"
printf '{"numStartups": 3, "abime' > $H/.claude.json
echo "== run 4 avec CLAUDE_CODE_RESTORE_CONFIG_FROM_BACKUP=1"; cl CLAUDE_CODE_RESTORE_CONFIG_FROM_BACKUP=1
echo "json valide apres run 4: $(python3 -c "import json,sys;d=json.load(open(sys.argv[1]));print('oui, numStartups=',d.get('numStartups'))" $H/.claude.json 2>/dev/null || echo non)"
kill $mp; wait $mp 2>/dev/null; rm -rf $H
