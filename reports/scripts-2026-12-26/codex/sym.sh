#!/bin/bash
# usage: sym.sh <n179|n180> ; cas de liens symboliques sous le sandbox workspace-write (/tmp exclu)
V=$1; B=/tmp/veille-work-2026-12-26/codex; export CODEX_HOME=$B/home
C=$B/$V/node_modules/.bin/codex
rm -rf $B/s-$V && mkdir -p $B/s-$V/ws/.git $B/s-$V/outside && cd $B/s-$V
ln -s ../outside ws/linkdir            # A : lien dans l'espace de travail vers l'extérieur
ln -s ws wslink                        # B : espace de travail ouvert via un lien
touch outside/f.txt; ln -s ../outside/f.txt ws/linkfile   # C : lien vers un fichier extérieur
OPTS="-c sandbox_mode=workspace-write -c sandbox_workspace_write.exclude_slash_tmp=true -c sandbox_workspace_write.exclude_tmpdir_env_var=true"
echo "== $($C --version 2>/dev/null)"
(cd ws && $C sandbox $OPTS -- sh -c 'echo A > linkdir/a.txt; echo "A lien-dossier rc=$?"; echo C >> linkfile; echo "C lien-fichier rc=$?"; echo D > .git/config; echo "D .git rc=$?"; echo E > ok.txt; echo "E normal rc=$?"' 2>&1 | grep -v WARNING)
(cd wslink && $C sandbox $OPTS -- sh -c 'echo B > b.txt; echo "B via-lien rc=$?"' 2>&1 | grep -v WARNING)
echo "outside/ : $(ls outside | tr '\n' ' ') ; f.txt=$(cat outside/f.txt | tr '\n' ' ')"
