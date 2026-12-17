#!/bin/bash
# Lancé à la place de claude : consigne l'argv dans $WRAPLOG, copie le stdin reçu dans $WRAPLOG.stdin, puis exécute le binaire embarqué ($REAL).
printf 'LANCE pid=%s argv=%s\n' "$$" "$*" >> "$WRAPLOG"
exec "$REAL" "$@" < <(tee -a "$WRAPLOG.stdin")
