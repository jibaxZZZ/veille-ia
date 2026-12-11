#!/bin/bash
# usage: MODE=plain|linkdir|linkproj purge.sh <version> <args purge...>
# HOME isolé ; projet P=/tmp/veille-work-2026-12-11/cc/proj/pp ; transcript factice dans ~/.claude/projects/<P encodé>/
# plain : dossiers normaux ; linkdir : ~/.claude/projects -> $D/cible-$$ ; linkproj : seul le dossier du projet est un lien
D=/tmp/veille-work-2026-12-11/cc; v=$1; shift; H=$D/home-$$; P=$D/proj/pp; mkdir -p $H/.claude $P
ENC=$(echo $P | sed 's#[/.]#-#g'); T=$D/cible-$$
case $MODE in
 plain) mkdir -p $H/.claude/projects/$ENC ; R=$H/.claude/projects/$ENC ;;
 linkdir) mkdir -p $T/$ENC; ln -s $T $H/.claude/projects; R=$T/$ENC ;;
 linkproj) mkdir -p $H/.claude/projects $T/$ENC; ln -s $T/$ENC $H/.claude/projects/$ENC; R=$T/$ENC ;;
esac
echo '{"type":"user","message":{"role":"user","content":"x"},"sessionId":"11111111-1111-1111-1111-111111111111","cwd":"'$P'"}' > $R/11111111-1111-1111-1111-111111111111.jsonl
echo "{\"projects\":{\"$P\":{\"hasTrustDialogAccepted\":true}}}" > $H/.claude.json
cd $P; timeout 60 env -i PATH=/opt/node22/bin:/usr/bin:/bin HOME=$H $D/v$v/node_modules/.bin/claude purge "$@" < /dev/null 2>&1 | sed "s#$H#~#g; s#$T#<cible>#g" | cut -c1-200
echo "cli_exit=${PIPESTATUS[0]}"
echo "--- restant: transcripts_dans_cible=$(find $T -name "*.jsonl" 2>/dev/null | wc -l) transcripts_sous_projects_hors_lien=$(find $H/.claude/projects -name "*.jsonl" 2>/dev/null | wc -l) liens_restants=$(find $H/.claude -maxdepth 2 -type l | wc -l) entree_claude_json=$(grep -c "$P" $H/.claude.json 2>/dev/null)"
rm -rf $H $T
