#!/bin/bash
# usage: mt.sh <v1.1.2|v1.1.3> <cas> [serveur] : écrit config.yaml (filtre du cas) dans un HERMES_HOME jetable puis lance `hermes mcp test <serveur>`.
cd /tmp/veille-work-2027-01-02/hermes
v=$1; cas=$2; name=${3:-t3}; H=$PWD/home-$v-$cas; rm -rf $H; mkdir -p $H/.hermes
case $cas in
  none)    f='' ;;
  include) f='    tools: {include: ["api_get_*"]}' ;;
  exclude) f='    tools: {exclude: ["api_patch_page"]}' ;;
  list)    f='    tools: ["api_get_self"]' ;;
  all)     f='    tools: all' ;;
  typo)    f='    tools: {include: ["api_get_slef"]}' ;;
  baddict) f='    tools: {include: {a: 1}}' ;;
esac
cmd="python3"; [ "$cas" = broken ] && cmd="/nonexistent/python-absent"
printf 'mcp_servers:\n  t3:\n    command: %s\n    args: ["-I", "%s/scripts/srv3.py"]\n%s\n' "$cmd" "$PWD" "$f" > $H/.hermes/config.yaml
echo "== $v cas=$cas serveur=$name"; [ -n "$f" ] && echo "config:$f"
timeout 120 env -i PATH=/usr/bin:/bin HOME=$H HERMES_HOME=$H/.hermes NO_COLOR=1 $v/bin/hermes mcp test $name 2>&1 | grep -v '^\s*$'
echo "hermes_exit=${PIPESTATUS[0]}"
