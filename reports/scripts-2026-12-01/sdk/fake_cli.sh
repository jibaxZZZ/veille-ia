#!/bin/bash
# Faux exécutable Claude Code : consigne argv (un argument par ligne) et la 1re ligne lue sur stdin, puis sort en code 1.
L=/tmp/veille-work-2026-12-01/sdk/logs/fake_cli.log
{ echo "argv:"; for a in "$@"; do echo "  [$a]"; done; IFS= read -r -t 5 line; echo "stdin1: ${line:0:600}"; } > $L
exit 1
