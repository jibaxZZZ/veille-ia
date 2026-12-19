#!/bin/bash
# usage: [MOCKTOOLFILE=<json>] [MOCKCMD="<cmd>"] [SETTINGS=<json projet>] [MOCKUSER=1] [CMDFILE=<fichier .md>] case.sh <version> <args claude...>
# MOCKFINAL=multi|think : forme de la réponse finale. MCPCFG=<json> : écrit en $P/mcp.json (__S__ = dossier scripts), à passer avec --mcp-config mcp.json.
# Faux /v1/messages sur 18981, HOME et projet isolés (a.txt). CMDFILE copié en .claude/commands/prix.md du projet. GITINIT=1 : dépôt git dans le projet. __P__ dans MOCKTOOLFILE = chemin du projet. CDSUB=1 : claude lancé dans le sous-dossier sub/ du projet.
# HOMEPREP=<cmd> : lancé dans le HOME isolé avant claude. PREP=<cmd> : lancé dans le projet avant claude ; POST=<cmd> : lancé dans le projet après, sortie affichée. XENV/NOKEY : variables en plus / à la place de la clé.
# Affiche ensuite le contenu du HOME et du projet, puis le journal du faux serveur.
D=/tmp/veille-work-2026-12-19/cc; v=$1; shift; log=$D/logs/mock-$v-$$.log; : > $log
H=$D/home-$$; P=$D/proj/p-$$; mkdir -p $H/garde $P; echo contenu > $P/a.txt; echo temoin > $H/garde/temoin.txt
if [ -n "$SETTINGS" ]; then mkdir -p $P/.claude; cp "$SETTINGS" $P/.claude/settings.json; fi
[ -n "$MCPCFG" ] && sed "s#__S__#$D/scripts#g" "$MCPCFG" > $P/mcp.json
if [ -n "$GITINIT" ]; then (cd $P && git init -q && git add a.txt && git -c user.email=t@t -c user.name=t commit -qm i); fi
if [ -n "$CMDFILE" ]; then mkdir -p $P/.claude/commands; cp "$CMDFILE" $P/.claude/commands/$(basename $CMDFILE); fi
[ -n "$MOCKTOOLFILE" ] && sed "s#__P__#$P#g" "$MOCKTOOLFILE" > $D/logs/tool-$$.json && MOCKTOOLFILE=$D/logs/tool-$$.json
MOCKHDR="$MOCKHDR" MOCKSYS="$MOCKSYS" MOCKFINAL="$MOCKFINAL" MOCKTOOLFILE="$MOCKTOOLFILE" MOCKCMD="$MOCKCMD" MOCKUSER="$MOCKUSER" python3 -I $D/scripts/mock_api.py 18981 $log & mp=$!; sleep 1
[ -n "$HOMEPREP" ] && (cd $H && bash -c "$HOMEPREP")
[ -n "$PREP" ] && (cd $P && bash -c "$PREP")
W=$P; [ -n "$CDSUB" ] && mkdir -p $P/sub && W=$P/sub
cd $W; timeout 120 env -i ${XENV} PATH=/opt/node22/bin:/usr/bin:/bin HOME=$H ANTHROPIC_BASE_URL=http://127.0.0.1:18981 ${NOKEY:-ANTHROPIC_API_KEY=fausse-cle-test} \
  CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC=1 CLAUDE_CODE_MAX_RETRIES=0 \
  $D/v$v/node_modules/.bin/claude "$@" < ${STDINFILE:-/dev/null} 2>&1 | cut -c1-${CUT:-300}
echo "cli_exit=${PIPESTATUS[0]}"; kill $mp; wait $mp 2>/dev/null
echo "HOME existe: $([ -d $H ] && echo oui || echo NON) | temoin: $(cat $H/garde/temoin.txt 2>/dev/null || echo ABSENT)"
echo "fichiers projet: $(cd $P && ls | tr '\n' ' ')"
[ -f $P/u.txt ] && echo "u.txt: $(cat $P/u.txt)" && echo "u.txt octets: $(od -An -c $P/u.txt | tr -s " " | head -2)"
[ -n "$POST" ] && echo "apres: $(cd $P && bash -c "$POST" 2>&1 | tr '\n' ' ')"
echo "--- requetes faux serveur:"; cat $log; rm -rf $H
