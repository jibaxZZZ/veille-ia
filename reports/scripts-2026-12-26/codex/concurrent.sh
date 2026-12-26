#!/bin/bash
# usage: concurrent.sh <n179|n180> ; 8 sandboxes en parallèle avec le profil (alias=read), compte les échecs
V=$1; B=/tmp/veille-work-2026-12-26/codex; F=$B/d-$V
$B/scripts/deny-alias.sh $V read > /dev/null 2>&1   # prépare le dossier
export CODEX_HOME=$F/home; C=$B/$V/node_modules/.bin/codex
for r in 1 2 3; do
  for i in $(seq 8); do ( $C sandbox -P p -C $F/workspace -- sh -c 'sleep 0.$((RANDOM%5)); cat public/p.txt >/dev/null && ! cat private/child/canary 2>/dev/null' >/dev/null 2>$F/err$i; echo $? > $F/rc$i ) & done; wait
  echo "$V tour $r : codes = $(cat $F/rc* | sort | uniq -c | tr '\n' ' ') ; erreurs = $(cat $F/err* | grep -v WARNING | sort -u | head -3 | tr '\n' ' ')"
  rm -f $F/rc* $F/err*
done
