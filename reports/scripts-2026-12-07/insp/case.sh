#!/bin/bash
# usage: case.sh <version> <format:defaut|json|text> <method> ; serveur hostile en stdio, HOME isolé.
D=/tmp/veille-work-2026-12-07/insp; v=$1; fmt=$2; meth=$3; H=$D/home-$v-$$; mkdir -p $H
extra=(); [ "$fmt" != defaut ] && extra=(--format "$fmt")
[ "$meth" = tools/call ] && extra+=(--tool-name echo_hostile)
out=$D/logs/out-$v-$fmt-${meth//\//_}.bin
timeout 60 env -i PATH=/opt/node22/bin:/usr/bin:/bin HOME=$H \
  $D/v$v/node_modules/.bin/mcp-inspector --cli "${extra[@]}" --method "$meth" /usr/local/bin/python3 -I $D/scripts/hostile_server.py > $out 2>&1
echo "cli_exit=$?"; head -c 600 $out | cat -v; echo
python3 -I $D/scripts/check_bytes.py $out; rm -rf $H
