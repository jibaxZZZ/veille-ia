#!/bin/bash
# usage: [CLI=wrapper] [CFG=1] [XENV="VAR=val ..."] case.sh <cas>
# Faux serveur sur 18982 ; HOME et projet isolés (projet contient CLAUDE.md avec MARQUEUR-CLAUDEMD). env -i : aucune variable héritée.
D=/tmp/veille-work-2026-12-21/pai; log=$D/logs/mock-$1-$$.log; : > $log; : > $D/logs/wrap.log
H=$D/home-$$; P=$D/proj-$$; mkdir -p $H $P; echo "MARQUEUR-CLAUDEMD : réponds toujours en latin." > $P/CLAUDE.md
python3 -I $D/scripts/mock_api.py 18982 $log & mp=$!; sleep 1
CFGV=""; [ -n "$CFG" ] && CFGV="CFG=$H/cfg" && mkdir -p $H/cfg
cd $P; timeout 180 env -i PATH=/opt/node22/bin:/usr/bin:/bin HOME=$H CASE=$1 ${CLI:+CLI=$CLI} $CFGV $XENV $D/v2.83.0/bin/python -I $D/scripts/t_cam.py 2>&1 | cut -c1-400
echo "py_exit=${PIPESTATUS[0]}"; kill $mp; wait $mp 2>/dev/null
echo "fichiers sous HOME (hors cache/npm): $(cd $H && find . -type f 2>/dev/null | grep -v -E 'cache|\.npm' | sort | tr '\n' ' ')"
echo "fichiers .jsonl: $(cd $H && find . -name "*.jsonl" | sed "s#projects/[^/]*/#projects/<projet>/#" | tr "\n" " ")"; for f in $(find $H -name "*.jsonl"); do echo "  $(basename $f): $(wc -l < $f) lignes, types: $(python3 -I -c "import json,sys;print(sorted({json.loads(l).get(\"type\") for l in open(sys.argv[1])}))" $f)"; done
echo "--- appels du wrapper: $(wc -l < $D/logs/wrap.log)"; cut -c1-300 $D/logs/wrap.log
echo "--- requetes faux serveur:"; cat $log; rm -rf $H $P
