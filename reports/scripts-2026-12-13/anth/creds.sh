#!/bin/bash
# credential_process factice : chaque appel renvoie une nouvelle « génération » d'identifiants valables 15 min (comme un rôle assumé duration_seconds=900)
f="$1"; n=$(( $(cat "$f" 2>/dev/null || echo 0) + 1 )); echo $n > "$f"
exp=$(date -u -d '+900 seconds' +%Y-%m-%dT%H:%M:%SZ)
printf '{"Version":1,"AccessKeyId":"AKIAFAUXGEN%03d","SecretAccessKey":"secret-factice-gen%03d","SessionToken":"jeton-factice-gen%03d","Expiration":"%s"}\n' $n $n $n "$exp"
