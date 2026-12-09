#!/bin/bash
# usage: MOCKCMD="<commande Bash proposée par le faux modèle>" [SETTINGS='<json>'] case.sh <version> <args claude...>
# SKILLS=1 : crée deux skills de projet (mkskills.sh). MOCKGREP=a,b : termes cherchés dans les requêtes.
# Faux /v1/messages sur 18981, HOME et projet isolés ; le projet contient a.txt. Affiche ensuite le contenu du projet.
D=/tmp/veille-work-2026-12-09/cc; v=$1; shift; log=$D/logs/mock-$v-$$.log; : > $log
H=$D/home-$$; P=$D/proj/p-$$; mkdir -p $H $P; echo contenu > $P/a.txt
# BLOCKTRANSCRIPT=1 : ~/.claude/projects est un fichier ordinaire, donc le transcript ne peut pas être écrit.
[ -n "$BLOCKTRANSCRIPT" ] && { mkdir -p $H/.claude; echo x > $H/.claude/projects; }
[ -n "$SKILLS" ] && bash $D/scripts/mkskills.sh $P
if [ -n "$SETTINGS" ]; then mkdir -p $P/.claude; echo "$SETTINGS" > $P/.claude/settings.json; fi
MOCKCMD="$MOCKCMD" MOCKGREP="$MOCKGREP" python3 -I $D/scripts/mock_api.py 18981 $log & mp=$!; sleep 1
cd $P; timeout 120 env -i PATH=/opt/node22/bin:/usr/bin:/bin HOME=$H ANTHROPIC_BASE_URL=http://127.0.0.1:18981 ANTHROPIC_API_KEY=fausse-cle-test \
  CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC=1 CLAUDE_CODE_MAX_RETRIES=0 \
  $D/v$v/node_modules/.bin/claude "$@" < /dev/null 2>&1 | cut -c1-300
echo "cli_exit=${PIPESTATUS[0]}"; kill $mp; wait $mp 2>/dev/null
echo "fichiers projet: $(cd $P && ls | tr '\n' ' ')"
echo "--- requetes faux serveur:"; cat $log; rm -rf $H
