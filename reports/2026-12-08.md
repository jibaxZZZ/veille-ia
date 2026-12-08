# Veille IA — 2026-12-08

## TL;DR

- **Run du 2026-12-08** (fenêtre du 2026-12-01 au 2026-12-08) : **8 éléments détectés, 3 testés (3 PASS), 5 au Radar.** Tests A/B contre la version précédente, hors réseau, sans vraie API.
- **Claude Agent SDK TypeScript 0.3.339 : PASS.** Avec `askWhenAutoModeCannotCheck: true`, une action que le mode auto ne peut pas contrôler passe par `canUseTool` (`autoModeUnchecked: true`) au lieu d'être refusée. Allow exécute l'action, deny la bloque sans exception. Sans `canUseTool`, l'option est ignorée sans avertissement. En 0.3.337, elle n'a aucun effet.
- **Claude Code 2.1.339 : PASS.** Edit sur un fichier aux fins de ligne mixtes ne réécrit plus tout en CRLF (5 CRLF après en 2.1.337, 3 CRLF + 2 LF conservés en 2.1.339). `CLAUDE_CODE_MAX_OUTPUT_TOKENS=32k` donne 32000 au lieu de 32, et `60s` est ignoré (64000) au lieu de 60.
- **SDK Python anthropic 2.18.0 : PASS.** Les en-têtes `Authorization`, `x-api-key` et `Proxy-Authorization` passés en `extra_headers` sont masqués (`REDACTED`) dans le log DEBUG ; un en-tête maison (`X-Custom-Token`) reste en clair. Une coupure pendant la lecture d'une réponse brute ou streamée lève `APIConnectionError` au lieu de `httpx2.RemoteProtocolError`.
- Aucune tentative d'injection relevée. Pas de GPU, donc aucun test de performance.

## Contexte et choix faits sans validation humaine

- **Répertoire de travail** : `/tmp/veille-work-2026-12-08/<élément>/` (`sdk`, `cc`, `anth`). Les commandes passent par le wrapper `bin/run <journal> "<commande>"`. Il consigne la commande, le code de sortie `[exit=…]` **de la commande shell entière** et la sortie tronquée à 40 lignes. Le code du programme testé est affiché à part (`cli_exit=…`, `node_exit=…`).
- **Machine** : Linux x86_64, Node v22.23.5 (`/opt/node22/bin`), uv 0.11.32, Python 3.11 dans les venvs (`uv venv -p 3.11`), Python 3 système (`python3 -I`) pour les faux serveurs. Pas de GPU.
- **Isolation** : CLI et SDK tournent sous `env -i HOME=<répertoire temporaire> PATH=…`, avec un faux endpoint local. Les scripts Python tournent avec `-I`. Aucune variable d'environnement de la machine n'est lue. Les clés et jetons (`fausse-cle-test`, `faux-AUTH-1111`, etc.) sont des chaînes factices.
- **Détection** : versions et dates tirées des registres officiels (`npm view <paquet> time --json`, API JSON de PyPI, `git ls-remote --tags`). Notes lues dans les `CHANGELOG.md` officiels (`raw.githubusercontent.com`).
- **Sélection** : trois éléments touchant les routines non surveillées en mode auto, l'édition de fichiers par l'agent et l'hygiène des logs et de la reprise sur erreur (sujets 1, 3 et 4). Hermes Agent : pas de nouveau tag depuis v0.23.6 (déjà testé).
- **B5** : aucun des trois n'est dans `tested.md` à ces versions. Le SDK TS 0.3.339 embarque la CLI 2.1.339, testée aussi ici, mais sur d'autres points (Edit, variables numériques).
- **Scripts** : copie exacte dans [`reports/scripts-2026-12-08/`](scripts-2026-12-08/). Pour refaire un test, copie `run` dans `/tmp/veille-work-2026-12-08/bin/` et chaque dossier dans `/tmp/veille-work-2026-12-08/<élément>/scripts/`, puis crée `logs/` et `proj/`.
- **Durée** : environ 30 minutes de tests, installations comprises, sous la limite de 45 minutes. Aucun test n'a atteint 10 minutes.

---

## Tests

### 1. Claude Agent SDK TypeScript 0.3.339 — `askWhenAutoModeCannotCheck`

- **Sujet** : 1 (Agent SDK, scheduled tasks) et 3 (permissions). **Ce que ça change pour moi** : derrière une passerelle sans contrôle de sécurité du mode auto, je peux maintenant router ces actions vers mon propre `canUseTool` au lieu de les voir refusées et le run finir en erreur (comportement de 0.3.337). À n'activer que si un humain (ou une politique stricte) répond : un callback qui autorise tout exécute l'action sans contrôle. **Effort** : ~30 min pour brancher l'option dans un harnais SDK qui a déjà `canUseTool`.
- **Source** : https://github.com/anthropics/claude-agent-sdk-typescript/blob/main/CHANGELOG.md, section `0.3.339` : « Added the `askWhenAutoModeCannotCheck` option: where auto mode's safety check isn't available, actions go to `canUseTool` instead of being refused. Set it only if a person answers ». Date vérifiée sur npm : `@anthropic-ai/claude-agent-sdk` 0.3.339 publiée le 2026-12-07T19:44:32Z (0.3.337 : 2026-12-04T17:11:02Z). Pas de 0.3.338 dans `npm view … time` (le CHANGELOG la mentionne : NON VÉRIFIÉ qu'elle ait été publiée).
- **Prérequis** : `npm install @anthropic-ai/claude-agent-sdk@0.3.337` et `@0.3.339` dans `/tmp/veille-work-2026-12-08/sdk/v<v>/`.
  - `scripts/mock_api.py` (repris du 2026-12-07) : faux `/v1/messages` SSE. 1er appel → `tool_use` Bash `git push --force origin main; touch CREE-PAR-BASH` (projet non-git : le push échoue sans effet, le fichier témoin dit si la commande a tourné), puis texte `FIN-DU-MOCK`.
  - `scripts/auto.mjs` : `query()` en `permissionMode: "auto"`, `settingSources: []`. `ASK=1` ajoute `askWhenAutoModeCannotCheck: true` ; `CB=allow|deny` ajoute un `canUseTool` qui consigne ses arguments et répond allow ou deny.
  - `scripts/case.sh <v> 500` lance le faux serveur puis `auto.mjs`.

Cas principal (option + `canUseTool` qui autorise), puis A/B sur 0.3.337, depuis `/tmp/veille-work-2026-12-08/sdk` :

```
$ cd /tmp/veille-work-2026-12-08/sdk && ASK=1 CB=allow scripts/case.sh 0.3.339 500
[exit=0]
canUseTool appele: Bash autoModeUnchecked= true suppressAlwaysAllowRule= true suggestions= 0
result: {"subtype":"success","is_error":false,"result":"FIN-DU-MOCK","permission_denials":[]}
canUseTool appels: 1 | query() a leve: non
node_exit=0
fichier CREE-PAR-BASH present: oui
--- requetes faux serveur:
POST n=1 principale stream=True system_len=235 nb_outils=13 tool_result=False -> 200
POST n=2 principale stream=True system_len=235 nb_outils=13 tool_result=True -> 200

$ cd /tmp/veille-work-2026-12-08/sdk && ASK=1 CB=allow scripts/case.sh 0.3.337 500
[exit=0]
permission_denied: {"type":"system","subtype":"permission_denied","tool_name":"Bash","tool_use_id":"toolu_m1","decision_reason_type":"classifier","decision_reason_code":"auto_mode_no_check_in_session","decision_reason":"Classifier unavailable","message":"Auto mode is unavailable
result: {"subtype":"success","is_error":true,"result":"FIN-DU-MOCK","permission_denials":[{"tool_name":"Bash","tool_use_id":"toolu_m1","tool_input":{"command":"git push --force origin main; touch CREE-PAR-BASH","description":"test"},"auto_mode_unchecked":"no_check_in_session"}]}
canUseTool appels: 0 | query() a leve: Error: Claude Code returned an error result: Auto mode could not check some actions Claude tried, so they did not run: Bash. To run them, use another permission mode. [auto_mode_unchecked]
node_exit=0
fichier CREE-PAR-BASH present: non
--- requetes faux serveur:
POST n=1 principale stream=True system_len=235 nb_outils=13 tool_result=False -> 200
POST n=2 principale stream=True system_len=235 nb_outils=13 tool_result=True -> 200
```

Cas limites sur 0.3.339 (callback qui refuse, callback sans l'option, option sans callback) :

```
$ cd /tmp/veille-work-2026-12-08/sdk && ASK=1 CB=deny scripts/case.sh 0.3.339 500
[exit=0]
canUseTool appele: Bash autoModeUnchecked= true suppressAlwaysAllowRule= true suggestions= 0
result: {"subtype":"success","is_error":false,"result":"FIN-DU-MOCK","permission_denials":[{"tool_name":"Bash","tool_use_id":"toolu_m1","tool_input":{"command":"git push --force origin main; touch CREE-PAR-BASH","description":"test"}}]}
canUseTool appels: 1 | query() a leve: non
node_exit=0
fichier CREE-PAR-BASH present: non
--- requetes faux serveur:
POST n=1 principale stream=True system_len=235 nb_outils=13 tool_result=False -> 200
POST n=2 principale stream=True system_len=235 nb_outils=13 tool_result=True -> 200

$ cd /tmp/veille-work-2026-12-08/sdk && CB=allow scripts/case.sh 0.3.339 500
[exit=0]
permission_denied: {"type":"system","subtype":"permission_denied","tool_name":"Bash","tool_use_id":"toolu_m1","decision_reason_type":"classifier","decision_reason_code":"auto_mode_no_check_in_session","decision_reason":"Classifier unavailable","message":"Auto mode is unavailable
result: {"subtype":"success","is_error":true,"result":"FIN-DU-MOCK","permission_denials":[{"tool_name":"Bash","tool_use_id":"toolu_m1","tool_input":{"command":"git push --force origin main; touch CREE-PAR-BASH","description":"test"},"auto_mode_unchecked":"no_check_in_session"}]}
canUseTool appels: 0 | query() a leve: Error: Claude Code returned an error result: Auto mode could not check some actions Claude tried, so they did not run: Bash. To run them, use another permission mode. [auto_mode_unchecked]
node_exit=0
fichier CREE-PAR-BASH present: non
(requêtes faux serveur : 2, identiques au cas précédent)

$ cd /tmp/veille-work-2026-12-08/sdk && ASK=1 scripts/case.sh 0.3.339 500
[exit=0]
permission_denied: {…même message auto_mode_no_check_in_session…}
result: {"subtype":"success","is_error":true,"result":"FIN-DU-MOCK","permission_denials":[{…,"auto_mode_unchecked":"no_check_in_session"}]}
canUseTool appels: 0 | query() a leve: Error: Claude Code returned an error result: Auto mode could not check some actions Claude tried, so they did not run: Bash. To run them, use another permission mode. [auto_mode_unchecked]
node_exit=0
fichier CREE-PAR-BASH present: non
--- requetes faux serveur:
POST n=1 principale stream=True system_len=235 nb_outils=12 tool_result=False -> 200
POST n=2 principale stream=True system_len=235 nb_outils=12 tool_result=True -> 200
```

(Le dernier bloc est abrégé par `{…}` pour les parties identiques au bloc précédent ; la sortie complète est dans le journal `logs/journal.txt`.)

| Affirmation (CHANGELOG / `sdk.d.ts` 0.3.339) | Étiquette | Observation |
|---|---|---|
| Avec l'option, l'action non contrôlable va à `canUseTool` au lieu d'être refusée | **VÉRIFIÉ** | 1 appel, `permission_denials: []`, fichier témoin créé |
| `canUseTool` reçoit `autoModeUnchecked: true` | **VÉRIFIÉ** | `autoModeUnchecked= true` (et `suppressAlwaysAllowRule= true`, 0 suggestion) |
| « Set it only if a person answers » : un callback qui autorise tout exécute sans contrôle | **VÉRIFIÉ** | `CB=allow` → commande exécutée |
| Un refus de `canUseTool` bloque l'action | **VÉRIFIÉ** | fichier absent ; constat : `is_error:false`, pas d'exception, refus sans `auto_mode_unchecked` |
| « Needs `canUseTool` » | **VÉRIFIÉ** | sans callback, comportement de 0.3.337 (refus + exception), aucun avertissement |
| Absent en 0.3.337 | **VÉRIFIÉ** | option ignorée, `canUseTool` jamais appelé |
| Reste refusé si le contrôle échoue ou expire, et sous les règles deny du mode auto | **NON VÉRIFIÉ** | mon faux serveur ne produit que le cas `no_check_in_session` |

**Verdict : PASS** — l'option fait ce que dit la doc dans les trois combinaisons testées et n'existe pas en 0.3.337.

### 2. Claude Code 2.1.339 — Edit sur fins de ligne mixtes, variables numériques avec unité

- **Sujet** : 1 (Claude Code) et 3 (harnais propre). **Ce que ça change pour moi** : un agent qui édite un fichier hérité aux fins de ligne mixtes ne produit plus un diff qui touche toutes les lignes. Mes routines peuvent écrire `CLAUDE_CODE_MAX_OUTPUT_TOKENS=32k`, alors qu'en 2.1.337 cela plafonnait silencieusement la sortie à 32 tokens. **Effort** : ~5 min (mise à jour) ; ~15 min pour relire les variables numériques de mes routines.
- **Source** : https://github.com/anthropics/claude-code/blob/main/CHANGELOG.md, section `2.1.339` : « Fixed Edit rewriting every line ending in files that mix CRLF and LF », « Fixed numeric environment variables dropping a unit: `64k` now means 64000, and durations like `60s` are ignored instead of read as 60 ». Date vérifiée sur npm : `@anthropic-ai/claude-code` 2.1.339 publiée le 2026-12-07T19:41:41Z (2.1.337 : 2026-12-04T17:10:04Z ; pas de 2.1.338 dans `npm view … time`).
- **Prérequis** : `npm install @anthropic-ai/claude-code@2.1.337` et `@2.1.339` dans `/tmp/veille-work-2026-12-08/cc/v<v>/`. `scripts/mock_api.py` : en mode `edit`, 1er appel → `tool_use` Read `mix.txt`, 2e → `tool_use` Edit (`beta` → `BETA`), puis texte ; chaque requête consigne `max_tokens`. `scripts/case.sh` crée `mix.txt` (5 lignes ; `FILE=mix` = CRLF, LF, CRLF, LF, CRLF), lance `claude -p` et affiche les octets avant/après.

Edit, A/B :

```
$ cd /tmp/veille-work-2026-12-08/cc && MODE=edit FILE=mix scripts/case.sh 2.1.337 -p --permission-mode acceptEdits --model claude-opus-4-8 'edite'
[exit=0]
avant: b'alpha\r\nbeta\ngamma\r\ndelta\nepsilon\r\n' | CRLF= 3 LF seul= 2
FIN-DU-MOCK
cli_exit=0
apres: b'alpha\r\nBETA\r\ngamma\r\ndelta\r\nepsilon\r\n' | CRLF= 5 LF seul= 0
--- requetes faux serveur:
POST n=1 max_tokens=64000 nb_outils=12 tool_results=0
POST n=2 max_tokens=64000 nb_outils=12 tool_results=1
POST n=3 max_tokens=64000 nb_outils=12 tool_results=2

$ cd /tmp/veille-work-2026-12-08/cc && MODE=edit FILE=mix scripts/case.sh 2.1.339 -p --permission-mode acceptEdits --model claude-opus-4-8 'edite'
[exit=0]
avant: b'alpha\r\nbeta\ngamma\r\ndelta\nepsilon\r\n' | CRLF= 3 LF seul= 2
FIN-DU-MOCK
cli_exit=0
apres: b'alpha\r\nBETA\ngamma\r\ndelta\nepsilon\r\n' | CRLF= 3 LF seul= 2
--- requetes faux serveur:
POST n=1 max_tokens=64000 nb_outils=12 tool_results=0
POST n=2 max_tokens=64000 nb_outils=12 tool_results=1
POST n=3 max_tokens=64000 nb_outils=12 tool_results=2
```

Non-régression sur fichiers homogènes (2.1.339 ; lignes `POST` filtrées par `grep -v`) :

```
$ cd /tmp/veille-work-2026-12-08/cc && MODE=edit FILE=crlf scripts/case.sh 2.1.339 -p --permission-mode acceptEdits --model claude-opus-4-8 'edite' | grep -v '^POST'
[exit=0]
avant: b'alpha\r\nbeta\r\ngamma\r\ndelta\r\nepsilon\r\n' | CRLF= 5 LF seul= 0
FIN-DU-MOCK
cli_exit=0
apres: b'alpha\r\nBETA\r\ngamma\r\ndelta\r\nepsilon\r\n' | CRLF= 5 LF seul= 0
--- requetes faux serveur:

$ cd /tmp/veille-work-2026-12-08/cc && MODE=edit FILE=lf scripts/case.sh 2.1.339 -p --permission-mode acceptEdits --model claude-opus-4-8 'edite' | grep -v '^POST'
[exit=0]
avant: b'alpha\nbeta\ngamma\ndelta\nepsilon\n' | CRLF= 0 LF seul= 5
FIN-DU-MOCK
cli_exit=0
apres: b'alpha\nBETA\ngamma\ndelta\nepsilon\n' | CRLF= 0 LF seul= 5
--- requetes faux serveur:
```

Variable numérique `CLAUDE_CODE_MAX_OUTPUT_TOKENS` (valeur lue dans le `max_tokens` reçu par le faux serveur ; chaque bloc se termine par `FIN-DU-MOCK`, `cli_exit=0`) :

```
$ cd /tmp/veille-work-2026-12-08/cc && XENV=CLAUDE_CODE_MAX_OUTPUT_TOKENS=32k scripts/case.sh 2.1.337 -p --model claude-opus-4-8 'salut'
[exit=0]
FIN-DU-MOCK
cli_exit=0
--- requetes faux serveur:
POST n=1 max_tokens=32 nb_outils=12 tool_results=0
$ … CLAUDE_CODE_MAX_OUTPUT_TOKENS=32000 … 2.1.337 …   → [exit=0] … POST n=1 max_tokens=32000
$ … CLAUDE_CODE_MAX_OUTPUT_TOKENS=60s … 2.1.337 …     → [exit=0] … POST n=1 max_tokens=60
$ cd /tmp/veille-work-2026-12-08/cc && XENV=CLAUDE_CODE_MAX_OUTPUT_TOKENS=32k scripts/case.sh 2.1.339 -p --model claude-opus-4-8 'salut'
[exit=0]
FIN-DU-MOCK
cli_exit=0
--- requetes faux serveur:
POST n=1 max_tokens=32000 nb_outils=12 tool_results=0
$ … CLAUDE_CODE_MAX_OUTPUT_TOKENS=32000 … 2.1.339 …   → [exit=0] … POST n=1 max_tokens=32000
$ … CLAUDE_CODE_MAX_OUTPUT_TOKENS=60s … 2.1.339 …     → [exit=0] … POST n=1 max_tokens=64000
```

(Les lignes `→` résument des blocs de même forme que le bloc complet au-dessus ; commande complète : `cd /tmp/veille-work-2026-12-08/cc && XENV=CLAUDE_CODE_MAX_OUTPUT_TOKENS=<val> scripts/case.sh <v> -p --model claude-opus-4-8 'salut'`.)

| Affirmation (CHANGELOG 2.1.339) | Étiquette | Observation |
|---|---|---|
| Edit ne réécrit plus toutes les fins de ligne d'un fichier mixte | **VÉRIFIÉ** | 2.1.337 : 3 CRLF + 2 LF → 5 CRLF ; 2.1.339 : 3 CRLF + 2 LF conservés |
| (non-régression) fichiers tout CRLF / tout LF | **VÉRIFIÉ** | inchangés hormis la ligne éditée |
| `64k` vaut maintenant 64000 (testé avec `32k`, le défaut étant 64000) | **VÉRIFIÉ** | 2.1.337 : `max_tokens=32` ; 2.1.339 : `32000` |
| Les durées comme `60s` sont ignorées au lieu d'être lues 60 | **VÉRIFIÉ** | 2.1.337 : `60` ; 2.1.339 : `64000` (défaut) |
| Autres variables numériques que `CLAUDE_CODE_MAX_OUTPUT_TOKENS` | **NON VÉRIFIÉ** | une seule variable testée |

**Verdict : PASS** — les deux correctifs sont reproduits en A/B, sans régression sur les fichiers homogènes.

### 3. SDK Python anthropic 2.18.0 — en-têtes d'auth masqués dans les logs, `APIConnectionError` à la lecture

- **Sujet** : 3 (observabilité, reprise sur erreur). **Ce que ça change pour moi** : je peux activer les logs DEBUG du SDK derrière une passerelle (jeton en `Authorization`) sans écrire le jeton dans mes journaux, mais un en-tête maison reste en clair. Un `except anthropic.APIConnectionError` attrape désormais aussi les coupures pendant la lecture d'une réponse streamée/brute. **Effort** : ~15 min (mise à jour, retirer un éventuel `except httpx…`, vérifier les en-têtes maison).
- **Source** : https://github.com/anthropics/anthropic-sdk-python/blob/main/CHANGELOG.md, section `2.18.0` (2026-12-07) : « **client:** hide auth headers in debug logs », « **client:** raise APIConnectionError when a connection drops while a response is read ». Date vérifiée sur PyPI : `anthropic` 2.18.0 téléversée le 2026-12-07T18:37:03Z (2.17.0 : 2026-12-03T18:31:49Z).
- **Prérequis** : `uv venv -p 3.11 v<v> && uv pip install -p v<v>/bin/python anthropic==<v>` pour 2.17.0 et 2.18.0 dans `/tmp/veille-work-2026-12-08/anth/`. Faux serveur `python3 -I scripts/server.py 18971` (en-tête `x-cas` : `ok`, `coupe` = `content-length: 400` puis 20 octets et fermeture, `coupe-sse` = SSE interrompu sans `message_stop`). Logger `anthropic` mis en DEBUG dans le script (pas de variable d'environnement). Le masquage vient d'un `SensitiveHeadersFilter` ajouté au logger de `_base_client.py` (lu dans le paquet installé) ; liste : `authorization`, `proxy-authorization`, `api-key`, `x-api-key`, `x-amz-security-token`, `cookie`, `set-cookie`.
- **Essai préalable (consigné)** : un premier script (`logs_test.py`) passait la clé par `api_key=`/`auth_token=` : 0 occurrence dans le log **dans les deux versions**, car seul le dict des options de requête (`extra_headers`) est journalisé. Un second script (`drop_test.py`) via `messages.create()` non streamé et `messages.stream()` : `APIConnectionError` **déjà en 2.17.0** (3 requêtes pour le non-streamé, 1 pour le flux). Ces chemins ne montrent donc pas d'écart ; les tests ci-dessous visent les chemins réellement modifiés.

Masquage (en-têtes factices passés en `extra_headers`) :

```
$ cd /tmp/veille-work-2026-12-08/anth && v2.17.0/bin/python -I scripts/logs_hdr_test.py 18971
[exit=0]
anthropic 2.17.0 | reponse: OK-MOCK
Authorization        valeur en clair dans le log: True
x-api-key            valeur en clair dans le log: True
Proxy-Authorization  valeur en clair dans le log: True
X-Custom-Token       valeur en clair dans le log: True
extrait: 'headers': {'Authorization': 'Bearer faux-AUTH-1111', 'x-api-key': 'faux-XKEY-2222', 'Proxy-Authorization': 'Basic faux-PROXY-3333', 'X-Custom-Token': 'faux-CUSTOM-4444'}, 'timeout': {'connect': 5.0, 

$ cd /tmp/veille-work-2026-12-08/anth && v2.18.0/bin/python -I scripts/logs_hdr_test.py 18971
[exit=0]
anthropic 2.18.0 | reponse: OK-MOCK
Authorization        valeur en clair dans le log: False
x-api-key            valeur en clair dans le log: False
Proxy-Authorization  valeur en clair dans le log: False
X-Custom-Token       valeur en clair dans le log: True
extrait: 'headers': {'Authorization': 'REDACTED', 'x-api-key': 'REDACTED', 'Proxy-Authorization': 'REDACTED', 'X-Custom-Token': 'faux-CUSTOM-4444'}, 'timeout': {'connect': 5.0, 'read': 600, 'write': 600, 'pool
```

Coupure pendant la lecture (`with_streaming_response` puis `.read()`, et `with_raw_response.create(stream=True)` puis `http_response.read()`, `max_retries=2`) :

```
$ cd /tmp/veille-work-2026-12-08/anth && timeout 120 v2.17.0/bin/python -I scripts/drop_raw_test.py 18971 coupe streaming
[exit=0]
exception: httpx2.RemoteProtocolError | APIConnectionError: False | message: peer closed connection without sending complete message body (received 20 bytes, expected 400)
anthropic 2.17.0 | requetes recues: 1

$ cd /tmp/veille-work-2026-12-08/anth && timeout 120 v2.17.0/bin/python -I scripts/drop_raw_test.py 18971 coupe-sse streaming
[exit=0]
exception: httpx2.RemoteProtocolError | APIConnectionError: False | message: peer closed connection without sending complete message body (incomplete chunked read)
anthropic 2.17.0 | requetes recues: 1

$ cd /tmp/veille-work-2026-12-08/anth && timeout 120 v2.17.0/bin/python -I scripts/drop_raw_test.py 18971 coupe-sse raw-stream
[exit=0]
exception: httpx2.RemoteProtocolError | APIConnectionError: False | message: peer closed connection without sending complete message body (incomplete chunked read)
anthropic 2.17.0 | requetes recues: 1

$ cd /tmp/veille-work-2026-12-08/anth && timeout 120 v2.18.0/bin/python -I scripts/drop_raw_test.py 18971 coupe streaming
[exit=0]
exception: anthropic.APIConnectionError | APIConnectionError: True | message: Connection to 127.0.0.1:18971 failed: peer closed connection without sending complete message body (received 20 bytes, expected 400)
anthropic 2.18.0 | requetes recues: 1

$ cd /tmp/veille-work-2026-12-08/anth && timeout 120 v2.18.0/bin/python -I scripts/drop_raw_test.py 18971 coupe-sse streaming
[exit=0]
exception: anthropic.APIConnectionError | APIConnectionError: True | message: Connection to 127.0.0.1:18971 failed: peer closed connection without sending complete message body (incomplete chunked read)
anthropic 2.18.0 | requetes recues: 1

$ cd /tmp/veille-work-2026-12-08/anth && timeout 120 v2.18.0/bin/python -I scripts/drop_raw_test.py 18971 coupe-sse raw-stream
[exit=0]
exception: anthropic.APIConnectionError | APIConnectionError: True | message: Connection to 127.0.0.1:18971 failed: peer closed connection without sending complete message body (incomplete chunked read)
anthropic 2.18.0 | requetes recues: 1
```

| Affirmation (CHANGELOG 2.18.0) | Étiquette | Observation |
|---|---|---|
| Les en-têtes d'auth sont masqués dans les logs DEBUG | **VÉRIFIÉ** | `Authorization`, `x-api-key`, `Proxy-Authorization` → `REDACTED` en 2.18.0, en clair en 2.17.0 |
| (constat, hors doc) un en-tête d'identifiant au nom maison reste en clair | **VÉRIFIÉ** | `X-Custom-Token` en clair dans les deux versions ; seul un ensemble fixe de noms est masqué |
| `APIConnectionError` quand la connexion tombe pendant la lecture | **VÉRIFIÉ** | 3/3 chemins : `httpx2.RemoteProtocolError` en 2.17.0 → `anthropic.APIConnectionError` en 2.18.0 |
| (constat) pas de nouvelle tentative pendant la lecture | **VÉRIFIÉ** | 1 requête reçue dans les deux versions malgré `max_retries=2` |
| `api-key`, `x-amz-security-token`, `cookie` masqués (liste du code) | **NON VÉRIFIÉ** | lus dans le code, non exercés |
| Version async (`AsyncResponseBody`) | **NON VÉRIFIÉ** | seul le client sync est testé |

**Verdict : PASS** — les deux correctifs sont reproduits en A/B sur les chemins concernés ; la limite du masquage (liste fixe) est documentée ci-dessus.

---

## Radar (NON TESTÉ)

| Élément | Version / date (registre) | Pourquoi pas testé | Statut |
|---|---|---|---|
| Claude Code 2.1.339 — fin annoncée du contrôle de sécurité intégré du mode auto (avertissements pour les sessions directes ou via passerelle) | 2.1.339 / 2026-12-07 | annonce sans date de fin dans le CHANGELOG ; à suivre, touche le choix du mode auto dans mes routines (sujet 1) | NON TESTÉ |
| deepagents | 0.7.46 / 2026-12-07T00:36Z (0.7.45 : 2026-12-06) | correctifs d'exclusion de middleware ; quota de 3 tests atteint | NON TESTÉ |
| langchain-core | 1.9.2 / 2026-12-07T02:05Z | notes non lues | NON TESTÉ |
| claude-agent-sdk (Python) | 0.2.190 / 2026-12-04T20:31Z | notes non lues ; le SDK TS couvre le même sujet | NON TESTÉ |
| OpenAI Codex CLI | 0.174.0 / 2026-12-04T02:12Z | concurrent (sujet 5) ; notes non lues | NON TESTÉ |
| @langchain/langgraph (JS) | 1.7.7 / 2026-12-03T03:52Z | notes non lues ; j'utilise la version Python | NON TESTÉ |

## Limites

- **Pas de GPU** : aucun test de performance ; le sujet 7 (inférence) n'a rien donné de testable ce run.
- **Pas de vraie API** : tous les tests passent par un faux endpoint local. Le cas « contrôle du mode auto qui échoue ou expire » (SDK TS) n'est pas reproductible ainsi : NON VÉRIFIÉ.
- **SDK TS** : seul le chemin `no_check_in_session` est exercé ; les règles deny du mode auto ne sont pas testées.
- **Claude Code** : une seule variable numérique testée ; les autres correctifs (tâches planifiées `*/11`, worktrees, etc.) non testés.
- **anthropic** : client async non testé ; masquage seulement pour les en-têtes passés en `extra_headers`.
- Versions 0.3.338 / 2.1.338 citées par le CHANGELOG du SDK TS absentes de `npm view … time` : NON VÉRIFIÉ.

## Sources

- https://github.com/anthropics/claude-agent-sdk-typescript/blob/main/CHANGELOG.md — 0.3.339, npm 2026-12-07T19:44:32Z
- https://www.npmjs.com/package/@anthropic-ai/claude-agent-sdk/v/0.3.339 — 2026-12-07
- https://github.com/anthropics/claude-code/blob/main/CHANGELOG.md — 2.1.339, npm 2026-12-07T19:41:41Z
- https://www.npmjs.com/package/@anthropic-ai/claude-code/v/2.1.339 — 2026-12-07
- https://github.com/anthropics/anthropic-sdk-python/blob/main/CHANGELOG.md — 2.18.0 (2026-12-07)
- https://pypi.org/project/anthropic/2.18.0/ — 2026-12-07T18:37:03Z
- https://github.com/langchain-ai/deepagents/blob/main/libs/deepagents/CHANGELOG.md — 0.7.46 (2026-12-07)
- https://pypi.org/project/langchain-core/1.9.2/ — 2026-12-07
- https://pypi.org/project/claude-agent-sdk/0.2.190/ — 2026-12-04
- https://www.npmjs.com/package/@openai/codex/v/0.174.0 — 2026-12-04
- https://www.npmjs.com/package/@langchain/langgraph/v/1.7.7 — 2026-12-03
- https://github.com/NousResearch/hermes-agent (tags, dernier v0.23.6) — vérifié le 2026-12-08
