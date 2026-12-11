#!/bin/bash
# Faux exécutable Claude Code : consigne ses arguments (un par ligne) dans $ARGV_LOG puis lance la vraie CLI $REAL_CLI.
printf '%s\n' "$@" > "$ARGV_LOG"; exec "$REAL_CLI" "$@"
