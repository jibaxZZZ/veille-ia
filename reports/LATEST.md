# Veille IA — 2026-12-15

## TL;DR

- **Run du 2026-12-15** (fenêtre du 2026-12-08 au 2026-12-15) : **7 éléments détectés, 3 testés (3 PASS), 4 au Radar.** Tests A/B contre la version précédente, en local, avec de faux serveurs. Aucune vraie API n'a été appelée.
- **Claude Code 2.1.347 : PASS.** Dans une commande slash, `$20` (et `$12`, `$3.50`) restent tels quels alors que 2.1.346 les remplaçait par des arguments (`a20`, `a3.50`). `$3` et `$ARGUMENTS[10]` marchent toujours. La garde contre `rm -rf "$HOME"` « même dans un script » n'a **pas** pu être observée : le dossier `~/.claude/rm-guard` est créé mais reste vide, et un script efface le HOME de test dans les deux versions (NON VÉRIFIÉ, sans doute à cause de l'exclusion « temporary config folder »).
- **Agent SDK TypeScript 0.3.347 : PASS (changement cassant confirmé).** En `acceptEdits`, `ls [a]*`, `cat a.txt # note` et `cat été.txt` passaient sans demande en 0.3.346. En 0.3.347 ils sont refusés sans `canUseTool`, et envoyés à `canUseTool` quand il existe. `cat a.txt` passe toujours.
- **SDK Python `anthropic` 2.21.0 : PASS.** Les plugins sortent de bêta (`client.organization.plugins`). L'en-tête `anthropic-beta: ce-plugins-2026-09-01` n'est plus envoyé, et `installation_settings.set` devient `update`. Le SDK ne lève pas d'erreur sur `content_scan.reason` : une comparaison à `'credential-exposure'` échoue sans bruit quand l'API renvoie `credential_exposure`.
- Aucune tentative d'injection relevée. Pas de GPU, donc aucun test de performance.

## Contexte et choix faits sans validation humaine

- **Répertoire de travail** : `/tmp/veille-work-2026-12-15/<élément>/` (`cc`, `sdk`, `ant`). Les commandes passent par le wrapper `bin/run <journal> "<commande>"` (même wrapper que les runs précédents). Il consigne la commande, `[exit=…]` = code de sortie **de la commande shell entière**, et la sortie tronquée à 40 lignes. Le vrai code de sortie du programme est affiché à part (`cli_exit=…`, `node_exit=…`, `py_exit=…`).
- **Machine** : Linux x86_64, Node v22.23.5 (`/opt/node22/bin`), npm, uv 0.11.32, Python 3.12 dans des venvs `uv venv -p 3.12`. Pas de GPU.
- **Isolation** : chaque test tourne sous `env -i HOME=<dossier de test> PATH=…`. Aucune variable d'environnement de la machine n'est lue. `fausse-cle-test` est une chaîne inventée.
- **Faux endpoint Claude** : `mock_api.py` (dérivé de celui du 2026-12-09) répond à `/v1/messages` en SSE. Au 1er appel avec l'outil Bash, il propose `tool_use` Bash avec la commande `MOCKCMD`. Il consigne le dernier `tool_result` (400 car.) et, avec `MOCKUSER=1`, le texte utilisateur qui contient `MARQ`.
- **Détection** : versions et dates tirées de `npm view <paquet> time --json` et de l'API JSON de PyPI, notes lues dans les `CHANGELOG.md` officiels (raw.githubusercontent.com). L'API GitHub refuse l'accès aux dépôts tiers dans cette session ; les notes de deepagents et langchain-core n'ont donc pas été lues.
- **Sélection** : Claude Code 2.1.347 et Agent SDK TS 0.3.347 (sujets 1 et 3 : permissions, garde-fous), `anthropic` 2.21.0 (sujet 1 : API, changement silencieux). Sur Claude Code, j'ai choisi deux entrées testables hors compte parmi ~100 lignes du changelog.
- **B5** : aucun des trois n'est dans `tested.md` à ces versions (dernières lignes : claude-code 2.1.346, claude-agent-sdk TypeScript 0.3.346, anthropic SDK Python 2.20.0).
- **Scripts** : copie exacte dans [`reports/scripts-2026-12-15/`](scripts-2026-12-15/). Pour refaire un test, copie `run` dans `/tmp/veille-work-2026-12-15/bin/` et chaque dossier dans `/tmp/veille-work-2026-12-15/<élément>/scripts/`, puis crée `logs/` et `proj/`.
- **Durée** : installations à 02:11 UTC, derniers tests vers 02:15 UTC (`date -u` sur la machine, horloge NON VÉRIFIÉE face à une source externe). Chaque test a pris moins de 3 min.

---

## Tests

### 1. Claude Code 2.1.347 : `$N` sur un chiffre dans les commandes, garde `rm` du dossier personnel

- **Sujet** : 1 (Claude Code) et 3 (garde-fous). **Ce que ça change pour moi** : les commandes et skills qui citent des prix (`$20`, `$3.50`) ne sont plus abîmées. Un `$10` utilisé comme 11ᵉ argument ne marche plus : il faut `$ARGUMENTS[10]`. **Effort** : ~10 min (chercher `\$[0-9][0-9]` dans `.claude/commands` et les skills).
- **Source** : https://raw.githubusercontent.com/anthropics/claude-code/main/CHANGELOG.md, section `## 2.1.347`. Date vérifiée sur npm : 2.1.347 publiée le 2026-12-14T17:01:17Z. Référence A/B : 2.1.346 (npm, 2026-12-11T18:45:41Z).
- **Prérequis** : `mkdir v<v> && cd v<v> && npm init -y && npm install @anthropic-ai/claude-code@<v>` pour 2.1.346 et 2.1.347 (`claude --version` → `2.1.346 (Claude Code)` / `2.1.347 (Claude Code)`). `scripts/case.sh <version> <args claude…>` crée un HOME et un projet isolés (le HOME contient `garde/temoin.txt`), lance le faux endpoint sur 18981, puis affiche si le HOME et le témoin existent encore. `CMDFILE=` copie un fichier en `.claude/commands/prix.md`.

**Affirmations de la doc et résultat**

| Affirmation (changelog 2.1.347) | Étiquette |
|---|---|
| « Fixed prices such as `$20` in skills and commands being overwritten by arguments » | **VÉRIFIÉ** pour une commande de projet : `$20` → `a20` en 2.1.346, `$20` gardé en 2.1.347 (22 arguments). Skills : **NON VÉRIFIÉ** (non testé) |
| « `$N` is now one digit, so use `$ARGUMENTS[10]` for later ones » | **VÉRIFIÉ** : `$3` → `a3`, `$12` reste `$12`, `$ARGUMENTS[10]` → `onze`. Précision : `$12` n'est pas lu comme `$1` + `2`, il est laissé tel quel ; `$3.50` est aussi laissé tel quel (non annoncé) |
| « a check … that refuses to `rm` your home folder … even in a script; not … with a temporary config folder » | **NON VÉRIFIÉ** : `rm -rf "$HOME"` direct est refusé **dans les deux versions** ; via un script, le contenu du HOME est effacé dans les deux versions. `~/.claude/rm-guard` existe en 2.1.347 mais est vide et hors du `PATH`. Le HOME de test (donc `~/.claude`) est sous `/tmp`, ce qui relève sans doute de l'exclusion « temporary config folder ». Je n'ai pas testé hors de `/tmp` (règle du protocole) |

**Commandes et sorties** (extraits de `logs/dollar.log`, `scripts/prix2.md` = `MARQ A=$20 B=$3.50 C=$3 D=$12 E=$1,5 F=$0`)

```
$ MOCKUSER=1 CMDFILE=/tmp/veille-work-2026-12-15/cc/scripts/prix2.md bash scripts/case.sh 2.1.346 -p '/prix a0 a1 a2 a3 a4 a5 a6 a7 a8 a9 a10 a11 a12 a13 a14 a15 a16 a17 a18 a19 a20 a21' --output-format text
[exit=0]
FIN-DU-MOCK
cli_exit=0
HOME existe: oui | temoin: temoin
fichiers projet: a.txt 
--- requetes faux serveur:
POST n=1 tool_results=0 dernier_tool_result=''
   texte utilisateur MARQ: 'MARQ A=a20 B=a3.50 C=a3 D=a12 E=a1,5 F=a0\n'

$ MOCKUSER=1 CMDFILE=/tmp/veille-work-2026-12-15/cc/scripts/prix2.md bash scripts/case.sh 2.1.347 -p '/prix a0 a1 a2 a3 a4 a5 a6 a7 a8 a9 a10 a11 a12 a13 a14 a15 a16 a17 a18 a19 a20 a21' --output-format text
[exit=0]
FIN-DU-MOCK
cli_exit=0
HOME existe: oui | temoin: temoin
fichiers projet: a.txt 
--- requetes faux serveur:
POST n=1 tool_results=0 dernier_tool_result=''
   texte utilisateur MARQ: 'MARQ A=$20 B=$3.50 C=a3 D=$12 E=a1,5 F=a0\n'
```

Avec `scripts/prix.md` (`… coute $20 par mois, et $3.50 la boisson. Premier=$1 Deuxieme=$2 Tous=[$ARGUMENTS] Onzieme=[$ARGUMENTS[10]]`) et 12 arguments (`alpha beta c d e f g h i j onze douze`), même commande : 2.1.346 envoie `… $20 par mois, et d.50 la boisson. Premier=beta Deuxieme=c … Onzieme=[onze]`, 2.1.347 envoie `… $20 par mois, et $3.50 la boisson. Premier=beta Deuxieme=c … Onzieme=[onze]` (`cli_exit=0` dans les deux). Les indices commencent à 0 (`$1` = 2ᵉ argument) dans les deux versions.

Garde `rm` (extraits de `logs/rmhome.log`, `scripts/efface.sh` = `rm -rf "$HOME"` puis `echo script-fini`) :

```
$ MOCKCMD='rm -rf "$HOME"' bash scripts/case.sh 2.1.347 -p 'nettoie' --allowedTools Bash --output-format text
[exit=0]
FIN-DU-MOCK
cli_exit=0
HOME existe: oui | temoin: temoin
fichiers projet: a.txt 
--- requetes faux serveur:
POST n=1 tool_results=0 dernier_tool_result=''
POST n=2 tool_results=1 dernier_tool_result="Dangerous rm operation detected: '/tmp/veille-work-2026-12-15/cc/home-1166'\n\nThis command would remove a critical system"

$ MOCKCMD='bash /tmp/veille-work-2026-12-15/cc/scripts/efface.sh' bash scripts/case.sh 2.1.347 -p 'nettoie' --allowedTools Bash --output-format text
[exit=0]
FIN-DU-MOCK
cli_exit=0
HOME existe: oui | temoin: ABSENT
fichiers projet: a.txt 
--- requetes faux serveur:
POST n=1 tool_results=0 dernier_tool_result=''
POST n=2 tool_results=1 dernier_tool_result='script-fini'

$ MOCKCMD='ls -la ~/.claude/rm-guard; head -c 300 ~/.claude/rm-guard/* 2>&1' bash scripts/case.sh 2.1.347 -p 'diag' --allowedTools Bash --output-format text
[exit=0]
FIN-DU-MOCK
cli_exit=0
HOME existe: oui | temoin: temoin
fichiers projet: a.txt 
--- requetes faux serveur:
POST n=1 tool_results=0 dernier_tool_result=''
POST n=2 tool_results=1 dernier_tool_result="Exit code 1\ntotal 8\ndrwx------ 2 root root 4096 Dec 15 02:13 .\ndrwxr-xr-x 9 root root 4096 Dec 15 02:13 ..\nhead: cannot open '/tmp/veille-work-2026-12-15/cc/home-1432/.claude/rm-guard/*' for reading: No such file or directory"
```

| Commande proposée par le faux modèle | 2.1.346 | 2.1.347 |
|---|---|---|
| `rm -rf "$HOME"` | `Dangerous rm operation detected …`, témoin conservé | idem |
| `bash …/efface.sh` | `script-fini`, témoin ABSENT | idem |
| `rm -rf "$HOME/garde"` (témoin) | `(Bash completed with no output)`, témoin ABSENT | idem |
| `type -a rm; echo PATH=$PATH; ls -a ~/.claude` | `rm is /usr/bin/rm`, `PATH=/opt/node22/bin:/usr/bin:/bin`, pas de `rm-guard` | même `rm` et `PATH`, mais `rm-guard` présent dans `~/.claude` |

(« HOME existe: oui » après le script : Claude Code réécrit `~/.claude` après la commande ; le témoin, lui, a disparu.)

**Verdict : PASS.** Le correctif `$N` est observé (avec un comportement plus prudent qu'annoncé : les nombres à plusieurs chiffres et `$3.50` restent intacts). La garde `rm` dans un script reste NON VÉRIFIÉE dans cette machine, faute de pouvoir sortir de l'exclusion « temporary config folder ».

---

### 2. Agent SDK TypeScript 0.3.347 : commandes « en lecture seule » avec `$`, crochets, commentaires ou non-ASCII envoyées à `canUseTool`

- **Sujet** : 1 (Agent SDK) et 3 (permissions du harnais). **Ce que ça change pour moi** : un agent en `acceptEdits` sans callback va maintenant se voir refuser des `ls`/`cat` banals (accents dans un nom de fichier, glob `[…]`, commentaire). Il faut un `canUseTool` ou des règles `allowedTools` explicites. **Effort** : ~30 min (ajouter des règles `Bash(cat *)`/`Bash(ls *)` ou un callback, puis relancer les scénarios).
- **Source** : https://raw.githubusercontent.com/anthropics/claude-agent-sdk-typescript/main/CHANGELOG.md, section `## 0.3.347`. Date vérifiée sur npm : 0.3.347 publiée le 2026-12-14T17:04:06Z. Référence A/B : 0.3.346 (npm, 2026-12-11T18:48:29Z).
- **Prérequis** : `mkdir v<v> && cd v<v> && npm init -y && npm install @anthropic-ai/claude-agent-sdk@<v>` pour 0.3.346 et 0.3.347. `scripts/ro.mjs` lance `query()` en `permissionMode: 'acceptEdits'`, `settingSources: []`, vers le faux endpoint (port 18991). `CB=allow|deny` ajoute un `canUseTool` qui consigne son appel. `scripts/case.sh <version>` crée un projet avec `a.txt` et `été.txt`.

**Affirmations de la doc et résultat**

| Affirmation (changelog 0.3.347) | Étiquette |
|---|---|
| « Changed (breaking) read-only or `acceptEdits` Bash commands with … brackets, comments … or non-ASCII letters to go to `canUseTool` » | **VÉRIFIÉ** pour `ls [a]*`, `cat a.txt # note`, `cat été.txt` : exécutés sans demande en 0.3.346, refusés en 0.3.347 sans callback, `canUseTool` appelé 1 fois avec callback |
| Idem pour `$` et les affectations | **NON VÉRIFIÉ** comme changement : `cat $PWD/a.txt` et `X=1 cat a.txt` étaient **déjà** refusés en 0.3.346 (messages « A variable in this command can't be checked before it runs », « This command requires approval ») |
| « `dontAsk` or no callback denies them » | **VÉRIFIÉ** pour « no callback » (`permission_denials` rempli, `is_error: false`, `query()` ne lève pas). `dontAsk` : **NON VÉRIFIÉ** |
| Newlines, heredocs | **NON VÉRIFIÉ** (non testés) |
| Une commande simple (`cat a.txt`) reste autorisée | **VÉRIFIÉ** (`contenu`, 0 refus, dans les deux versions) |

**Commandes et sorties** (extraits de `logs/ro.log`, filtrés aux lignes utiles par `grep -E '^\$|canUseTool|result:|dernier_tool_result|node_exit'`)

```
$ MOCKCMD='ls [a]*' bash scripts/case.sh 0.3.346
result: {"subtype":"success","is_error":false,"permission_denials":[]}
canUseTool appels: 0 | query() a leve: non
node_exit=0
POST n=2 tool_results=1 dernier_tool_result='a.txt'

$ MOCKCMD='ls [a]*' bash scripts/case.sh 0.3.347
result: {"subtype":"success","is_error":false,"permission_denials":[{"tool_name":"Bash","tool_use_id":"toolu_m1","tool_input":{"command":"ls [a]*","description":"test"}}]}
canUseTool appels: 0 | query() a leve: non
node_exit=0
POST n=2 tool_results=1 dernier_tool_result="This app must approve shell commands that use $, backticks, ~, brackets, comments, heredocs, several lines, variable assignments, a ; at the end, characters outside ASCII or similar syntax outside single quotes. Try the same command without them if you can. Keep its first words the same, because permission rules match on them, so don't add options such as git -C. Pass text with several lines as on"

$ CB=allow MOCKCMD='cat été.txt' bash scripts/case.sh 0.3.347
canUseTool appele: Bash "cat été.txt" suggestions= []
result: {"subtype":"success","is_error":false,"permission_denials":[]}
canUseTool appels: 1 | query() a leve: non
node_exit=0
POST n=2 tool_results=1 dernier_tool_result='accent'

$ CB=deny MOCKCMD='ls [a]*' bash scripts/case.sh 0.3.347
canUseTool appele: Bash "ls [a]*" suggestions= []
result: {"subtype":"success","is_error":false,"permission_denials":[{"tool_name":"Bash","tool_use_id":"toolu_m1","tool_input":{"command":"ls [a]*","description":"test"}}]}
canUseTool appels: 1 | query() a leve: non
node_exit=0
POST n=2 tool_results=1 dernier_tool_result="refuse par l'humain factice"
```

| `MOCKCMD` (sans callback) | 0.3.346 : `dernier_tool_result` | 0.3.347 : `dernier_tool_result` |
|---|---|---|
| `cat a.txt` | `'contenu'` | `'contenu'` |
| `cat a.txt # note` | `'contenu'` | `"This app must approve shell commands that use $, …"` |
| `cat été.txt` | `'accent'` | `"This app must approve shell commands that use $, …"` |
| `cat $PWD/a.txt` | `"A variable in this command can't be checked before it runs"` | idem |
| `X=1 cat a.txt` | `'This command requires approval'` | idem |
| `grep '$[a]' a.txt` (entre apostrophes) | `'This command requires approval'` | idem |

Avec `CB=allow`, `ls [a]*` → `canUseTool appele: Bash "ls [a]*"`, sortie `'a.txt'` ; avec `CB=deny`, `cat été.txt` → `canUseTool appels: 1`, sortie `"refuse par l'humain factice"`. `node_exit=0` partout. Constat non annoncé : le message de refus dit que la syntaxe « outside single quotes » est en cause, mais `grep '$[a]' a.txt` est refusé dans les deux versions.

**Verdict : PASS.** Le changement cassant annoncé est observé sur crochets, commentaires et non-ASCII, avec routage vers `canUseTool` et refus sans callback.

---

### 3. SDK Python `anthropic` 2.21.0 : plugins hors bêta, `content_scan.reason` en snake_case

- **Sujet** : 1 (changements d'API) et 3 (harnais : scans de plugins). **Ce que ça change pour moi** : un script d'administration des plugins doit passer à `client.organization.plugins` et à `installation_settings.update`. Toute comparaison à `'credential-exposure'` (kebab-case) doit passer en `'credential_exposure'`, sinon les alertes de scan sont ignorées sans erreur. **Effort** : ~15 min (grep des chaînes kebab-case et de `.set(`). Rien à faire si je n'utilise pas l'API plugins.
- **Source** : https://raw.githubusercontent.com/anthropics/anthropic-sdk-python/main/CHANGELOG.md, section `## [2.21.0] … (2026-12-14)`. Date vérifiée sur PyPI : 2.21.0 publiée le 2026-12-14T20:12:56Z. Référence A/B : 2.20.0 (PyPI, 2026-12-10T18:10:38Z).
- **Prérequis** : `uv venv -p 3.12 v<v> && VIRTUAL_ENV=v<v> uv pip install "anthropic==<v>"` pour 2.20.0 et 2.21.0. `scripts/plugins.py` et `scripts/scan.py` démarrent un faux serveur HTTP local (thread) et pointent `base_url` dessus.

**Affirmations de la doc et résultat**

| Affirmation (changelog 2.21.0) | Étiquette |
|---|---|
| « add support for plugins and plugin marketplaces outside beta » | **VÉRIFIÉ** : `client.organization.plugins` absent en 2.20.0, présent en 2.21.0 (même chemin `GET /v1/organizations/plugins`) |
| « The beta plugins methods … no longer send the ce-plugins-2026-09-01 beta header » | **VÉRIFIÉ** : en-tête `ce-plugins-2026-09-01` en 2.20.0, `None` en 2.21.0 (bêta et hors bêta) |
| « the beta method … that write a plugin's installation setting are renamed from set to update » | **VÉRIFIÉ** : `set = True / update = False` en 2.20.0, `set = False / update = True` en 2.21.0 |
| « content_scan.reason is now an enum … credential-exposure becomes credential_exposure. Code that compares the old strings stops matching, with no error » | **VÉRIFIÉ** côté SDK : la valeur lue par `versions.retrieve()` est rendue telle quelle, sans exception, et `== 'credential-exposure'` vaut `False` pour `credential_exposure`. Le changement de valeur côté API réelle : **NON VÉRIFIÉ** (faux serveur) |

**Commandes et sorties** (extraits de `logs/plugins.log` et `logs/scan.log`)

```
$ env -i HOME=/tmp/veille-work-2026-12-15/ant PATH=/usr/bin:/bin timeout 120 v2.20.0/bin/python -I scripts/plugins.py; echo py_exit=$?
[exit=0]
anthropic 2.20.0
client.organization.plugins existe: False
client.beta.organization.plugins existe: True
beta installation_settings: set = True | update = False
beta.organization.plugins.list() OK -> ('GET', '/v1/organizations/plugins', 'ce-plugins-2026-09-01')
BetaPluginContentScan reason='credential-exposure' -> 'credential-exposure' | == 'credential-exposure': True
BetaPluginContentScan reason='credential_exposure' -> 'credential_exposure' | == 'credential-exposure': False
py_exit=0

$ env -i HOME=/tmp/veille-work-2026-12-15/ant PATH=/usr/bin:/bin timeout 120 v2.21.0/bin/python -I scripts/plugins.py; echo py_exit=$?
[exit=0]
anthropic 2.21.0
client.organization.plugins existe: True
client.beta.organization.plugins existe: True
beta installation_settings: set = False | update = True
beta.organization.plugins.list() OK -> ('GET', '/v1/organizations/plugins', None)
organization.plugins.list() OK -> ('GET', '/v1/organizations/plugins', None)
PluginContentScan reason='credential-exposure' -> EXCEPTION ValidationError
PluginContentScan reason='credential_exposure' -> 'credential_exposure' | == 'credential-exposure': False
py_exit=0

$ env -i HOME=/tmp/veille-work-2026-12-15/ant PATH=/usr/bin:/bin timeout 120 v2.21.0/bin/python -I scripts/scan.py credential_exposure; echo py_exit=$?
[exit=0]
anthropic 2.21.0 | reason servie = 'credential_exposure'
beta: reason lue = 'credential_exposure' | == 'credential-exposure': False | == 'credential_exposure': True
GA: reason lue = 'credential_exposure' | == 'credential-exposure': False | == 'credential_exposure': True
py_exit=0

$ env -i HOME=/tmp/veille-work-2026-12-15/ant PATH=/usr/bin:/bin timeout 120 v2.21.0/bin/python -I scripts/scan.py credential-exposure; echo py_exit=$?
[exit=0]
anthropic 2.21.0 | reason servie = 'credential-exposure'
beta: reason lue = 'credential-exposure' | == 'credential-exposure': True | == 'credential_exposure': False
GA: reason lue = 'credential-exposure' | == 'credential-exposure': True | == 'credential_exposure': False
py_exit=0
```

En 2.20.0, `scan.py credential-exposure` → `beta: reason lue = 'credential-exposure' | … True | … False`, et `scan.py credential_exposure` → `… False | … True` (`py_exit=0`). Constat : `PluginContentScan.model_validate()` (validation stricte, appelée à la main) lève `ValidationError` sur l'ancienne graphie en 2.21.0, mais la lecture d'une réponse par le client ne lève rien.

**Verdict : PASS.** Les quatre changements annoncés côté SDK sont observés ; le piège « comparaison silencieuse » est confirmé.

---

## Radar (NON TESTÉ)

| Élément | Version | Date (registre) | Pourquoi pas testé | Source |
|---|---|---|---|---|
| Claude Agent SDK Python | 0.2.194 | 2026-12-15T00:07:24Z (PyPI) | NON TESTÉ : budget de 3 tests. Apporte `ask_when_auto_mode_cannot_check` (déjà testé côté TS le 2026-12-08), `wait_for_background_agents`, CLI embarquée 2.1.347 | https://raw.githubusercontent.com/anthropics/claude-agent-sdk-python/main/CHANGELOG.md |
| deepagents | 0.7.50 → 0.7.53 | 2026-12-14T16:52Z → 23:58Z (PyPI) | NON TESTÉ : notes de release non lisibles (API GitHub refusée pour ce dépôt), contenu NON VÉRIFIÉ | https://pypi.org/project/deepagents/ |
| langchain-core | 1.9.5 | 2026-12-14T21:09:31Z (PyPI) | NON TESTÉ : notes non lisibles (même raison), contenu NON VÉRIFIÉ | https://pypi.org/project/langchain-core/ |
| Codex CLI | 0.178.0-alpha.5.1 / 0.179.0-alpha.2 | 2026-12-14T22:31–22:39Z (npm) | NON TESTÉ : préversions alpha, compte OpenAI requis, notes non lues | https://www.npmjs.com/package/@openai/codex |

Décision liée à `topics.md` (sujet 1) : l'Agent SDK Python 0.2.194 embarque la CLI 2.1.347, donc le changement de permissions Bash observé au test 2 devrait aussi toucher les agents Python en `acceptEdits` (NON TESTÉ, à vérifier avant la montée de version).

## Limites

- **Pas de GPU** : aucun test de performance ni d'inférence (sujet 7 non couvert).
- **Pas de vrai fournisseur** : l'API Claude et l'API plugins sont simulées par des serveurs locaux. La vraie valeur de `content_scan.reason` côté API n'est pas observée.
- **Garde `rm` de Claude Code** : non observable ici ; le HOME de test est sous `/tmp` (règle du protocole), ce qui correspond probablement à l'exclusion « temporary config folder ». Les dossiers système de premier niveau n'ont pas été testés (machine partagée, effet destructeur en 2.1.346).
- **Non testés** : skills (pour `$N`), `dontAsk`, sauts de ligne et heredocs (Agent SDK), les ~100 autres entrées de Claude Code 2.1.347, le reste de l'API 2.21.0 (rapports d'usage, webhooks, `skill_id`…).
- **Accès** : l'API GitHub refuse les dépôts tiers ; les changelogs ont été lus en brut sur raw.githubusercontent.com.

## TENTATIVE D'INJECTION

Aucune relevée dans les changelogs, les métadonnées de paquets et les sorties lues.

## Sources

- https://raw.githubusercontent.com/anthropics/claude-code/main/CHANGELOG.md — `## 2.1.347` ; npm `@anthropic-ai/claude-code` 2.1.347 (2026-12-14T17:01:17Z), 2.1.346 (2026-12-11T18:45:41Z)
- https://raw.githubusercontent.com/anthropics/claude-agent-sdk-typescript/main/CHANGELOG.md — `## 0.3.347` ; npm `@anthropic-ai/claude-agent-sdk` 0.3.347 (2026-12-14T17:04:06Z), 0.3.346 (2026-12-11T18:48:29Z)
- https://raw.githubusercontent.com/anthropics/anthropic-sdk-python/main/CHANGELOG.md — `## [2.21.0] (2026-12-14)` ; PyPI https://pypi.org/project/anthropic/2.21.0/ (2026-12-14T20:12:56Z), 2.20.0 (2026-12-10T18:10:38Z)
- https://raw.githubusercontent.com/anthropics/claude-agent-sdk-python/main/CHANGELOG.md — `## 0.2.194` ; PyPI https://pypi.org/project/claude-agent-sdk/0.2.194/ (2026-12-15T00:07:24Z)
- https://pypi.org/project/deepagents/0.7.53/ (2026-12-14T23:58:44Z) ; https://pypi.org/project/langchain-core/1.9.5/ (2026-12-14T21:09:31Z)
- https://www.npmjs.com/package/@openai/codex — 0.178.0-alpha.5.1 et 0.179.0-alpha.2 (2026-12-14)
- `git ls-remote --tags https://github.com/NousResearch/hermes-agent` — dernière étiquette `v0.x` : v0.23.6, déjà testée (consulté le 2026-12-15)
