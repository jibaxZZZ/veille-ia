#!/bin/bash
# usage: deny-alias.sh <n179|n180> ; reprend le cas alias_grant_cannot_reopen_a_denied_child de la PR #68907 via un profil config.toml
V=$1; B=/tmp/veille-work-2026-12-26/codex; F=$B/d-$V
rm -rf $F && mkdir -p $F/home $F/workspace/private/child $F/workspace/public && cd $F
echo protected > workspace/private/child/canary; echo public > workspace/public/p.txt
ln -s $F/workspace/private/child extra
cat > home/config.toml <<TOML
[permissions.p]
extends = ":read-only"
[permissions.p.filesystem]
"$F/workspace" = "write"
"$F/workspace/private" = "deny"
"$F/extra" = "${2:-read}"
TOML
export CODEX_HOME=$F/home; C=$B/$V/node_modules/.bin/codex
echo "== $($C --version 2>/dev/null) ; accès de l'alias = ${2:-read}"
$C sandbox -P p -C $F/workspace -- sh -c '
cat private/child/canary; echo "lecture directe private/ rc=$?"
cat ../extra/canary; echo "lecture via alias rc=$?"
true > ../extra/canary; echo "écriture via alias rc=$?"
cat public/p.txt; echo "lecture public rc=$?"
echo w > w.txt; echo "écriture workspace rc=$?"' 2>&1 | grep -v WARNING
echo "canary sur l'hôte : '$(cat workspace/private/child/canary)'"
