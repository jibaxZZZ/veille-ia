#!/bin/bash
# Faux assistant d'en-têtes : compte ses appels dans $HOME/helper-calls et imprime un JSON selon HMODE.
c=$(( $(cat "$HOME/helper-calls" 2>/dev/null || echo 0) + 1 )); echo $c > "$HOME/helper-calls"
case "$HMODE" in
  ok) echo "{\"X-Gw-Token\": \"jeton-factice-$c\"}";;
  fail) echo "erreur volontaire" >&2; exit 1;;
  badjson) echo "pas du json";;
  slow) sleep 40; echo '{"X-Gw-Token": "lent"}';;
esac
