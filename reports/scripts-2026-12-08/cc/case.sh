#!/bin/bash
# usage: [MODE=ok|edit] [FILE=crlf|lf|mix] [XENV="VAR=val"] case.sh <version> <args claude...>
# Faux /v1/messages sur 18981, HOME et projet isolés. En MODE=edit, crée mix.txt (5 lignes alpha..epsilon) avec les fins de ligne FILE
# (mix = CRLF, LF, CRLF, LF, CRLF), lance claude, puis affiche les octets de fin de ligne avant/après.
D=/tmp/veille-work-2026-12-08/cc; v=$1; shift; log=$D/logs/mock-$v-$$.log; : > $log
H=$D/home-$$; P=$D/proj/p-$$; mkdir -p $H $P
case "${FILE:-mix}" in
  crlf) printf 'alpha\r\nbeta\r\ngamma\r\ndelta\r\nepsilon\r\n' > $P/mix.txt;;
  lf)   printf 'alpha\nbeta\ngamma\ndelta\nepsilon\n' > $P/mix.txt;;
  mix)  printf 'alpha\r\nbeta\ngamma\r\ndelta\nepsilon\r\n' > $P/mix.txt;;
esac
ends() { python3 -I -c "import sys;d=open(sys.argv[1],'rb').read();print(repr(d), '| CRLF=',d.count(b'\r\n'),'LF seul=',d.count(b'\n')-d.count(b'\r\n'))" $P/mix.txt; }
[ "${MODE:-ok}" = edit ] && echo "avant: $(ends)"
PROJ=$P python3 -I $D/scripts/mock_api.py 18981 $log ${MODE:-ok} & mp=$!; sleep 1
cd $P; timeout 120 env -i PATH=/opt/node22/bin:/usr/bin:/bin HOME=$H ANTHROPIC_BASE_URL=http://127.0.0.1:18981 ANTHROPIC_API_KEY=fausse-cle-test \
  CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC=1 CLAUDE_CODE_MAX_RETRIES=0 $XENV \
  $D/v$v/node_modules/.bin/claude "$@" < /dev/null 2>&1 | cut -c1-300
echo "cli_exit=${PIPESTATUS[0]}"; kill $mp; wait $mp 2>/dev/null
[ "${MODE:-ok}" = edit ] && echo "apres: $(ends)"
echo "--- requetes faux serveur:"; cat $log; rm -rf $H
