#!/bin/bash
# Hook factice : ajoute l'entrée JSON reçue (une ligne) dans $HOME/hooks.jsonl, ne décide rien.
cat >> "$HOME/hooks.jsonl"; echo >> "$HOME/hooks.jsonl"; exit 0
