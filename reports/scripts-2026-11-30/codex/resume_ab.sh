#!/bin/bash
# usage: resume_ab.sh <version> [override]  — session créée dans dirA (workspace-write + --add-dir extra), reprise depuis dirB.
v=$1; W=/tmp/veille-work-2026-11-30/codex; tag=$(echo "${2:-def}" | tr -c "a-zA-Z0-9" "_"); H="$W/home-$v-$tag"; rm -rf "$H"; mkdir -p $H $W/dirA $W/dirB $W/extra; cp $W/home/config.toml $H/
C="env -i HOME=$H CODEX_HOME=$H PATH=/usr/bin:/bin:/opt/node22/bin $W/n$v/node_modules/.bin/codex"
echo "== session initiale ($v) : cd dirB ; exec -s workspace-write -C dirA --add-dir extra"
cd $W/dirB && $C exec --skip-git-repo-check -s workspace-write -C $W/dirA --add-dir $W/extra "tour 1" </dev/null 2>&1 | grep -E "^(workdir|sandbox|session id):"
id=$(ls -t $(find $H/sessions -name '*.jsonl') | head -1 | sed -E 's/.*-([0-9a-f-]{36})\.jsonl/\1/')
echo "== reprise depuis dirB ${2:+avec $2}"
cd $W/dirB && $C exec --skip-git-repo-check $2 resume $id "tour 2" </dev/null 2>&1 | grep -E "^(workdir|sandbox|session id):|rror"
echo "code_sortie_reprise=${PIPESTATUS[0]}"
