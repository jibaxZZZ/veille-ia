#!/bin/bash
# usage: t.sh <version> <home> <args...> ; lance hermes approvals test dans un env vide
v=$1; h=$2; shift 2
env -i PATH=/usr/bin:/bin HOME=$PWD/$h HERMES_HOME=$PWD/$h/.hermes timeout 90 v$v/bin/hermes approvals test "$@" 2>&1 | grep -v -i "warning" | head -30
echo "hermes_exit=${PIPESTATUS[0]}"
