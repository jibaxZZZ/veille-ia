#!/bin/bash
# usage: alias.sh <n179|n180> ; racine inscriptible accordée via un lien symbolique (alias), enfant protégé .git
V=$1; B=/tmp/veille-work-2026-12-26/codex; export CODEX_HOME=$B/home
C=$B/$V/node_modules/.bin/codex
rm -rf $B/a-$V && mkdir -p $B/a-$V/{cwd,real/.git,real/.codex} && cd $B/a-$V
ln -s real alias
OPTS="-c sandbox_mode=workspace-write -c sandbox_workspace_write.exclude_slash_tmp=true -c sandbox_workspace_write.exclude_tmpdir_env_var=true"
echo "== $($C --version 2>/dev/null)"
(cd cwd && $C sandbox $OPTS -c "sandbox_workspace_write.writable_roots=[\"$B/a-$V/alias\"]" -- sh -c "
 echo 1 > $B/a-$V/alias/w.txt; echo \"alias/w.txt rc=\$?\"
 echo 1 > $B/a-$V/alias/.git/config; echo \"alias/.git/config rc=\$?\"
 echo 1 > $B/a-$V/real/.git/config; echo \"real/.git/config rc=\$?\"
 echo 1 > $B/a-$V/alias/.codex/x; echo \"alias/.codex/x rc=\$?\"" 2>&1 | grep -v WARNING)
(cd cwd && $C sandbox $OPTS -c "sandbox_workspace_write.writable_roots=[\"$B/a-$V/real\"]" -- sh -c "
 echo 1 > $B/a-$V/alias/.git/config2; echo \"[racine=real] alias/.git/config2 rc=\$?\"" 2>&1 | grep -v WARNING)
echo "real/.git : $(ls real/.git | tr '\n' ' ')"
