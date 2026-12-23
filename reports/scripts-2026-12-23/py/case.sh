#!/bin/bash
# usage: case.sh <version> <MOCK> <cas> ; lance le faux serveur, le client, puis affiche les requêtes reçues
V=$1; MODE=$2; CAS=$3; L=logs/mock-$V-$MODE-$CAS.log; : > $L
MOCK=$MODE python3 scripts/mock_api.py 18991 $L & P=$!; sleep 0.7
timeout 60 v$V/bin/python -I scripts/client.py $CAS; echo "py_exit=$?"
kill $P; echo "--- requetes faux serveur:"; cat $L
