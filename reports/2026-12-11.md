# Veille IA — 2026-12-11

## TL;DR

- **Run du 2026-12-11** (fenêtre du 2026-12-04 au 2026-12-11) : **8 éléments détectés, 3 testés (3 PASS), 5 au Radar.** Tests A/B contre une version précédente, hors réseau, sans vraie API.
- **Claude Code 2.1.345 : PASS.** `claude purge` ne dit plus « Purged » quand un lien symbolique l'empêche d'effacer : sortie 1 et liste de ce qui reste. En 2.1.341, il annonçait le succès et laissait le transcript. Les hooks PreToolUse, PostToolUse et Stop reçoivent maintenant `model` et `context_window.context_window_size`.
- **Claude Agent SDK TypeScript 0.3.345 : PASS.** `settingsDelivery: 'initialize'` retire les réglages inline (et leur `env`) de la ligne de commande, et ils restent appliqués. Avec une CLI 2.1.326, le lancement s'arrête net (option inconnue). Laisser l'option vide émet un `DeprecationWarning`. Le runtime 0.3.341 acceptait déjà l'option, mais sans type.
- **deepagents 0.7.49 : PASS.** `grep(ignore_case=True)` marche avec ripgrep et sans (accents compris), le motif reste littéral, et un backend ancien sans l'option est cherché en tenant compte de la casse, avec un message dans le log.
- Aucune tentative d'injection relevée. Pas de GPU, donc aucun test de performance.

## Contexte et choix faits sans validation humaine

- **Répertoire de travail** : `/tmp/veille-work-2026-12-11/<élément>/` (`cc`, `sdk`, `da`). Les commandes passent par le wrapper `bin/run <journal> "<commande>"`. Il consigne la commande, le code de sortie `[exit=…]` **de la commande shell entière** et la sortie tronquée à 40 lignes. Le code de sortie du programme testé est affiché à part (`cli_exit=…`, `node_exit=…`, `tsc_exit=…`).
- **Machine** : Linux x86_64, Node v22 (`/opt/node22/bin`), Python 3.12 dans les venvs deepagents (`uv venv -p 3.12`), Python 3 système (`python3 -I`) pour les faux serveurs, ripgrep dans `/usr/bin/rg`. Pas de GPU.
- **Isolation** : la CLI et le SDK tournent sous `env -i HOME=<répertoire temporaire> PATH=…`, avec un faux endpoint `/v1/messages` local. Aucune variable d'environnement de la machine n'est lue. `fausse-cle-test` et `valeur-factice-123` sont des chaînes factices.
- **Détection** : versions et dates tirées des registres (`npm view <paquet> time --json`, API JSON de PyPI, `git ls-remote --tags` pour Hermes Agent). Les notes viennent des `CHANGELOG.md` officiels (`raw.githubusercontent.com`). L'API GitHub est refusée pour les dépôts LangGraph et deepagents dans cette session, et les pages HTML des releases GitHub renvoient 403 : les notes de LangGraph 1.3.1/1.3.2 n'ont pas pu être lues.
- **Sélection** : la purge et les champs de hooks de Claude Code touchent l'hygiène des données et les harnais (sujets 1 et 3). `settingsDelivery` touche la fuite de secrets d'un harnais SDK (sujets 1 et 3). `ignore_case` de deepagents touche les outils fichiers d'un agent LangGraph (sujets 2 et 3). Hermes Agent : aucun nouveau tag depuis v0.23.6 (déjà testé).
- **B5** : aucun des trois n'est dans `tested.md` à ces versions (dernières lignes : Claude Code 2.1.341, SDK TS 0.3.341, deepagents 0.7.44).
- **Scripts** : copie exacte dans [`reports/scripts-2026-12-11/`](scripts-2026-12-11/). Pour refaire un test, copie `run` dans `/tmp/veille-work-2026-12-11/bin/` et chaque dossier dans `/tmp/veille-work-2026-12-11/<élément>/scripts/`, puis crée `logs/` et `proj/`. Installations : voir « Prérequis » de chaque test.
- **Durée** : installations lancées à 02:11 UTC, derniers tests vers 02:17 UTC selon `date -u` et les dates des journaux (horloge de la machine, NON VÉRIFIÉ face à une horloge externe). Bien sous les limites de 10 minutes par test et de 45 minutes au total.

---

## Tests

### 1. Claude Code 2.1.345 : `claude purge` face aux liens symboliques, nouveaux champs des hooks

- **Sujet** : 1 (Claude Code) et 3 (harnais). **Ce que ça change pour moi** : un script de nettoyage qui appelle `claude purge` peut se fier au code de sortie, alors qu'avant un `~/.claude/projects` lié (dotfiles, disque partagé) laissait les transcripts en place derrière un « Purged ». Un hook peut aussi adapter sa décision au modèle et à la taille de contexte sans deviner. **Effort** : ~15 min pour tester le code de sortie dans le script de nettoyage ; ~30 min pour un hook qui lit `model`.
- **Source** : https://github.com/anthropics/claude-code/blob/main/CHANGELOG.md, section `2.1.345` : « Fixed `claude purge` reporting success while leaving data behind when `~/.claude/projects`, or a project's folder in it, is a symlink; it now exits with status 1 and lists what to delete by hand » ; « Added `model` and `context_window.context_window_size` to what tool, permission and Stop hooks receive ». Date vérifiée sur npm : `@anthropic-ai/claude-code` 2.1.345 publiée le 2026-12-10T19:01:30Z (2.1.341 : 2026-12-09T18:20:46Z ; pas de 2.1.342 à 2.1.344 sur npm).
- **Prérequis** : `npm install @anthropic-ai/claude-code@2.1.341` et `@2.1.345` dans `/tmp/veille-work-2026-12-11/cc/v<v>/`.
  - `scripts/purge.sh` crée un HOME isolé, un transcript factice pour le projet `/tmp/veille-work-2026-12-11/cc/proj/pp` et une entrée dans `~/.claude.json`, puis lance `claude purge`. `MODE=plain` : dossiers normaux. `MODE=linkdir` : `~/.claude/projects` est un lien vers un dossier `cible`. `MODE=linkproj` : seul le dossier du projet est un lien. Ensuite il compte les transcripts restés dans `cible`, les liens restants et l'entrée dans `~/.claude.json`. Les lignes de sortie sont coupées à 200 caractères.
  - `scripts/hookcase.sh` déclare des hooks PreToolUse, PostToolUse et Stop qui enregistrent leur entrée JSON (`scripts/hook.sh`). `scripts/mock_tool.py` (port 18992) répond d'abord un `tool_use` Bash `echo hook-test`, puis du texte.

Purge d'un projet dont le dossier est un lien, A/B (lignes de plan filtrées par `grep -v`, filtre complet dans la commande) :

```
$ cd /tmp/veille-work-2026-12-11/cc && MODE=linkproj scripts/purge.sh 2.1.341 /tmp/veille-work-2026-12-11/cc/proj/pp -y | grep -vE '^\s*$|backups/|Purging deletes|config:|project entry|trust, history|Purge plan|dir:|^  *project transcripts|^  *all project'
[exit=0]
Deleted:
Purged 2 items for /tmp/veille-work-2026-12-11/cc/proj/pp.
cli_exit=0
--- restant: transcripts_dans_cible=1 transcripts_sous_projects_hors_lien=0 liens_restants=0 entree_claude_json=0

$ cd /tmp/veille-work-2026-12-11/cc && MODE=linkproj scripts/purge.sh 2.1.345 /tmp/veille-work-2026-12-11/cc/proj/pp -y | grep -vE '^\s*$|backups/|Purging deletes|config:|project entry|trust, history|Purge plan|dir:|^  *project transcripts|^  *all project'
[exit=0]
Deleted:
Couldn't delete 1 item:
    ~/.claude/projects/-tmp-veille-work-2026-12-11-cc-proj-pp is a link, so it was left. Another project may use the folder behind it. Delete only what this project saved there, then remove the link i
Saved the session ids and folder names of what's left, with this project's path, in ~/.claude/state/deleted-transcripts so that the next purge can find them.
cli_exit=1
--- restant: transcripts_dans_cible=1 transcripts_sous_projects_hors_lien=0 liens_restants=1 entree_claude_json=0
```

En 2.1.341, le lien a été supprimé, le transcript est resté dans la cible et la sortie annonce `Purged 2 items` avec le code 0.

`--all` quand `~/.claude/projects` est lui-même un lien, A/B :

```
$ cd /tmp/veille-work-2026-12-11/cc && MODE=linkdir scripts/purge.sh 2.1.341 --all -y | grep -vE '^\s*$|backups/|Purging deletes|config:|project entry|trust, history|Purge plan|dir:|^  *project transcripts|^  *all project'
[exit=0]
Deleted:
Purged 2 items across all projects.
cli_exit=0
--- restant: transcripts_dans_cible=1 transcripts_sous_projects_hors_lien=0 liens_restants=0 entree_claude_json=0

$ cd /tmp/veille-work-2026-12-11/cc && MODE=linkdir scripts/purge.sh 2.1.345 --all -y | grep -vE '^\s*$|backups/|Purging deletes|config:|project entry|trust, history|Purge plan|dir:|^  *project transcripts|^  *all project'
[exit=0]
Deleted:
Couldn't delete 1 item:
    ~/.claude/projects is a link, so it was left. Delete what Claude Code saved behind it, then remove the link if this message stays.
cli_exit=1
--- restant: transcripts_dans_cible=1 transcripts_sous_projects_hors_lien=0 liens_restants=1 entree_claude_json=0
```

Témoin sans lien (`MODE=plain`, `--all`) : `Purged 2 items across all projects.`, `cli_exit=0`, `transcripts_dans_cible=0 … liens_restants=0 entree_claude_json=0` dans les deux versions (journal `logs/purge2.log`).

Constat hors changelog : avec `~/.claude/projects` lié et un **chemin de projet** (sans `--all`), les deux versions effacent bien le transcript à travers le lien (le lien `projects` reste) et sortent en 0 :

```
$ cd /tmp/veille-work-2026-12-11/cc && MODE=linkdir scripts/purge.sh 2.1.341 /tmp/veille-work-2026-12-11/cc/proj/pp -y | grep -vE '^\s*$|backups/|Purging deletes|config:|project entry|trust, history|Purge plan|dir:|^  *project transcripts|^  *all project'
[exit=0]
Deleted:
Purged 2 items for /tmp/veille-work-2026-12-11/cc/proj/pp.
cli_exit=0
--- restant: transcripts_dans_cible=0 transcripts_sous_projects_hors_lien=0 liens_restants=1 entree_claude_json=0

$ cd /tmp/veille-work-2026-12-11/cc && MODE=linkdir scripts/purge.sh 2.1.345 /tmp/veille-work-2026-12-11/cc/proj/pp -y | grep -vE '^\s*$|backups/|Purging deletes|config:|project entry|trust, history|Purge plan|dir:|^  *project transcripts|^  *all project'
[exit=0]
Deleted:
Purged 2 items for /tmp/veille-work-2026-12-11/cc/proj/pp.
cli_exit=0
--- restant: transcripts_dans_cible=0 transcripts_sous_projects_hors_lien=0 liens_restants=1 entree_claude_json=0
```

Champs reçus par les hooks, A/B puis deux autres modèles en 2.1.345 :

```
$ cd /tmp/veille-work-2026-12-11/cc && scripts/hookcase.sh 2.1.341 claude-opus-4-8
[exit=0]
FIN-DU-MOCK
cli_exit=0
--- requetes faux serveur:
POST model=claude-opus-4-8 -> tool_use Bash
POST model=claude-opus-4-8 -> texte
--- entrees de hooks:
PreToolUse model= "<absent>" context_window= "<absent>"
PostToolUse model= "<absent>" context_window= "<absent>"
Stop model= "<absent>" context_window= "<absent>"

$ cd /tmp/veille-work-2026-12-11/cc && scripts/hookcase.sh 2.1.345 claude-opus-4-8
[exit=0]
FIN-DU-MOCK
cli_exit=0
--- requetes faux serveur:
POST model=claude-opus-4-8 -> tool_use Bash
POST model=claude-opus-4-8 -> texte
--- entrees de hooks:
PreToolUse model= "claude-opus-4-8" context_window= {"context_window_size": 1000000}
PostToolUse model= "claude-opus-4-8" context_window= {"context_window_size": 1000000}
Stop model= "claude-opus-4-8" context_window= {"context_window_size": 1000000}

$ cd /tmp/veille-work-2026-12-11/cc && scripts/hookcase.sh 2.1.345 'claude-sonnet-4-6[1m]'
[exit=0]
FIN-DU-MOCK
cli_exit=0
--- requetes faux serveur:
POST model=claude-sonnet-4-6 -> tool_use Bash
POST model=claude-sonnet-4-6 -> texte
--- entrees de hooks:
PreToolUse model= "claude-sonnet-4-6[1m]" context_window= {"context_window_size": 1000000}
PostToolUse model= "claude-sonnet-4-6[1m]" context_window= {"context_window_size": 1000000}
Stop model= "claude-sonnet-4-6[1m]" context_window= {"context_window_size": 1000000}

$ cd /tmp/veille-work-2026-12-11/cc && scripts/hookcase.sh 2.1.345 claude-haiku-4-5 | sed -n '/entrees/,$p'
[exit=0]
--- entrees de hooks:
PreToolUse model= "claude-haiku-4-5" context_window= {"context_window_size": 200000}
PostToolUse model= "claude-haiku-4-5" context_window= {"context_window_size": 200000}
Stop model= "claude-haiku-4-5" context_window= {"context_window_size": 200000}
```

(Premier essai de `hookcase.sh` raté : le prompt placé après `--allowedTools Bash` a été lu comme valeur de l'option, `cli_exit=1`. Corrigé en ajoutant `--` avant le prompt.)

| Affirmation (CHANGELOG 2.1.345) | Étiquette | Preuve |
|---|---|---|
| `claude purge` ne signale plus un succès quand le dossier d'un projet est un lien ; sortie 1 et liste | **VÉRIFIÉ** | 2.1.341 : `Purged 2 items`, code 0, transcript resté ; 2.1.345 : `Couldn't delete 1 item`, chemin listé, code 1 |
| Même chose quand `~/.claude/projects` est un lien | **VÉRIFIÉ** (avec `--all`) | 2.1.341 : succès annoncé, transcript resté ; 2.1.345 : code 1, `~/.claude/projects is a link` |
| Même cas, purge d'un seul projet par son chemin | constat | aucune perte en 2.1.341 ni en 2.1.345 : le transcript est effacé à travers le lien, code 0 |
| Hooks d'outil et Stop reçoivent `model` et `context_window.context_window_size` | **VÉRIFIÉ** | absents en 2.1.341 ; présents en 2.1.345 sur PreToolUse, PostToolUse et Stop (1 000 000 pour opus-4-8 et sonnet `[1m]`, 200 000 pour haiku-4-5) |
| Valeur de `model` (non documentée) | constat | le hook reçoit le nom demandé avec le suffixe `[1m]` (`claude-sonnet-4-6[1m]`), alors que la requête API part sans suffixe |
| Hooks de permission (`PermissionRequest`) reçoivent ces champs | **NON VÉRIFIÉ** | aucune demande de permission déclenchée (`--allowedTools Bash`) |

**Verdict : PASS.** Les deux changements testés se comportent comme annoncé, avec un écart net contre 2.1.341.

### 2. Claude Agent SDK TypeScript 0.3.345 : `settingsDelivery: 'initialize'`

- **Sujet** : 1 (Agent SDK) et 3 (harnais : secrets). **Ce que ça change pour moi** : un harnais qui passe des `settings` inline avec un `env` (jetons de passerelle, clés) les expose dans `ps` à tout utilisateur de la machine. Avec `'initialize'`, ils ne sont plus dans `argv`, mais il faut une CLI ≥ 2.1.327, sinon le lancement échoue. **Effort** : ~10 min (une option, plus un contrôle de la version de la CLI).
- **Source** : https://github.com/anthropics/claude-agent-sdk-typescript/blob/main/CHANGELOG.md, section `0.3.345` : « Added `settingsDelivery: 'initialize'`, which sends inline `settings` and `sandbox` to Claude Code once it has started, and not on its command line; needs Claude Code 2.1.327 or newer » ; « Deprecated leaving `settingsDelivery` unset ». Doc de l'option : commentaire JSDoc de `settingsDelivery` dans `sdk.d.ts` du paquet 0.3.345 (« an older one exits at startup with an unknown-option error » ; « an app that sets `pathToClaudeCodeExecutable` … with inline `settings` … and this option unset gets one `DeprecationWarning` per process »). Date vérifiée sur npm : `@anthropic-ai/claude-agent-sdk` 0.3.345 publiée le 2026-12-10T19:03:29Z (0.3.341 : 2026-12-09T18:21:44Z).
- **Prérequis** : `npm install @anthropic-ai/claude-agent-sdk@0.3.341` et `@0.3.345` dans `/tmp/veille-work-2026-12-11/sdk/v<v>/`. CLI réelles : celles du test 1 (2.1.341, 2.1.345) et `@anthropic-ai/claude-code@2.1.326` (antérieure à 2.1.327) dans `cc/v2.1.326/`. `typescript@5.9.3` dans `sdk/tsc/`.
  - `scripts/settings.mjs` lance `query()` avec `settings: { permissions: { deny: ["Bash"] }, env: { VEILLE_FAUX_SECRET: "valeur-factice-123" } }`, `allowedTools: ["Bash"]` et `pathToClaudeCodeExecutable` sur `scripts/wrap.sh`.
  - `wrap.sh` écrit ses arguments dans un fichier puis lance la vraie CLI.
  - `scripts/case.sh <sdk> <cli>` compte `--settings` et la valeur factice dans `argv`. `scripts/mock_tool.py` est sur le port 18993.
  - Indicateur d'application des réglages : si la règle `deny: ["Bash"]` est lue, Bash disparaît des outils (`init tools contient Bash: false`) et le faux serveur ne voit pas Bash. `NODENY=1` vide la règle (témoin).

```
$ cd /tmp/veille-work-2026-12-11/sdk && DELIV=unset scripts/case.sh 0.3.345 2.1.345
[exit=0]
(node:1983) [CLAUDE_SDK_SETTINGS_ARGV_DEPRECATED] DeprecationWarning: This app starts its own Claude Code (pathToClaudeCodeExecutable or spawnClaudeCodeProcess) and doesn't set settingsDelivery, so its inline settings or sandbox option go on Claude Code's comm
(Use `node --trace-deprecation ...` to show where the warning was created)
node warning: DeprecationWarning This app starts its own Claude Code (pathToClaudeCodeExecutable or spawnClaudeCodeProcess) and doesn't set settingsDelivery, so its inline settings or sandbox option go on Claude Code's command line, where other users of
init tools contient Bash: false
result: success is_error= false
query() a leve: non
node_exit=0
--- requetes faux serveur:
POST model=claude-opus-4-8 -> texte
--- argv CLI: --settings present=1 ; secret factice dans argv=1 ; options settings: --setting-sources= --settings 

$ cd /tmp/veille-work-2026-12-11/sdk && DELIV=argv scripts/case.sh 0.3.345 2.1.345
[exit=0]
init tools contient Bash: false
result: success is_error= false
query() a leve: non
node_exit=0
--- requetes faux serveur:
POST model=claude-opus-4-8 -> texte
--- argv CLI: --settings present=1 ; secret factice dans argv=1 ; options settings: --setting-sources= --settings 

$ cd /tmp/veille-work-2026-12-11/sdk && DELIV=initialize scripts/case.sh 0.3.345 2.1.345
[exit=0]
init tools contient Bash: false
result: success is_error= false
query() a leve: non
node_exit=0
--- requetes faux serveur:
POST model=claude-opus-4-8 -> texte
--- argv CLI: --settings present=0 ; secret factice dans argv=0 ; options settings: --setting-sources=

$ cd /tmp/veille-work-2026-12-11/sdk && NODENY=1 DELIV=initialize scripts/case.sh 0.3.345 2.1.345
[exit=0]
init tools contient Bash: true
result: success is_error= false
query() a leve: non
node_exit=0
--- requetes faux serveur:
POST model=claude-opus-4-8 -> tool_use Bash
POST model=claude-opus-4-8 -> texte
--- argv CLI: --settings present=0 ; secret factice dans argv=0 ; options settings: --setting-sources= 
```

CLI trop ancienne, puis A/B avec 0.3.341 :

```
$ cd /tmp/veille-work-2026-12-11/sdk && DELIV=initialize scripts/case.sh 0.3.345 2.1.326
[exit=0]
stderr: error: unknown option '--initialize-fields=settings'
query() a leve: Error: Claude Code process exited with code 1. stderr: error: unknown option '--initialize-fields=settings'
node_exit=0
--- requetes faux serveur:
--- argv CLI: --settings present=0 ; secret factice dans argv=0 ; options settings: --setting-sources= 

$ cd /tmp/veille-work-2026-12-11/sdk && DELIV=argv scripts/case.sh 0.3.345 2.1.326
[exit=0]
init tools contient Bash: false
result: success is_error= false
query() a leve: non
node_exit=0
--- requetes faux serveur:
POST model=claude-opus-4-8 -> texte
--- argv CLI: --settings present=1 ; secret factice dans argv=1 ; options settings: --setting-sources= --settings 

$ cd /tmp/veille-work-2026-12-11/sdk && DELIV=initialize scripts/case.sh 0.3.341 2.1.341
[exit=0]
init tools contient Bash: false
result: success is_error= false
query() a leve: non
node_exit=0
--- requetes faux serveur:
POST model=claude-opus-4-8 -> texte
--- argv CLI: --settings present=0 ; secret factice dans argv=0 ; options settings: --setting-sources= 

$ cd /tmp/veille-work-2026-12-11/sdk && DELIV=unset scripts/case.sh 0.3.341 2.1.341
[exit=0]
init tools contient Bash: false
result: success is_error= false
query() a leve: non
node_exit=0
--- requetes faux serveur:
POST model=claude-opus-4-8 -> texte
--- argv CLI: --settings present=1 ; secret factice dans argv=1 ; options settings: --setting-sources= --settings
```

Types TypeScript (`scripts/types.ts` : `const o: Options = { settingsDelivery: "initialize", … }`) :

```
$ cd /tmp/veille-work-2026-12-11/sdk/tsc && ./node_modules/.bin/tsc -p tsconfig-0.3.341.json; echo tsc_exit=$?
[exit=0]
../scripts/types.ts(3,22): error TS2353: Object literal may only specify known properties, and 'settingsDelivery' does not exist in type 'Options'.
tsc_exit=2

$ cd /tmp/veille-work-2026-12-11/sdk/tsc && ./node_modules/.bin/tsc -p tsconfig-0.3.345.json; echo tsc_exit=$?
[exit=0]
tsc_exit=0
```

(Premier essai avec `permissionMode: "bypassPermissions"` refusé par la CLI, qui tourne en root ici : `--dangerously-skip-permissions cannot be used with root/sudo privileges`, `query()` lève. Remplacé par `allowedTools: ["Bash"]`.)

| Affirmation (CHANGELOG 0.3.345 et JSDoc) | Étiquette | Preuve |
|---|---|---|
| `'initialize'` envoie les réglages inline hors de la ligne de commande | **VÉRIFIÉ** | `--settings` absent et valeur factice de `env` absente d'`argv` ; présents avec `argv` et sans option |
| Les réglages ainsi envoyés sont appliqués | **VÉRIFIÉ** | `deny: ["Bash"]` retire Bash dans les trois modes ; témoin sans règle : Bash présent et appelé |
| Une CLI plus ancienne que 2.1.327 sort au démarrage avec une erreur d'option inconnue | **VÉRIFIÉ** | 2.1.326 : `unknown option '--initialize-fields=settings'`, `query()` lève ; la même CLI marche en `argv` |
| Option laissée vide avec `pathToClaudeCodeExecutable` et réglages inline → un `DeprecationWarning` | **VÉRIFIÉ** | `[CLAUDE_SDK_SETTINGS_ARGV_DEPRECATED]` une fois en 0.3.345, absent en 0.3.341 et quand l'option est posée |
| « une seule fois par processus » sur plusieurs `query()` | **NON VÉRIFIÉ** | un seul `query()` par processus dans le test |
| Défaut actuel `'argv'` | **VÉRIFIÉ** | sans option : `--settings` dans `argv` |
| Option « ajoutée » en 0.3.345 | constat | le runtime 0.3.341 l'appliquait déjà (réglages hors `argv`) mais ses types la refusent (TS2353) ; ajout = types, doc et avertissement |
| Option `sandbox` envoyée de la même façon ; `@anthropic-ai/claude-agent-sdk/testing` ; correctif `setModel()` | **NON VÉRIFIÉ** | non testés |

**Verdict : PASS.** `'initialize'` sort les réglages et leur `env` de la ligne de commande et les applique. Une CLI trop ancienne bloque au démarrage, comme annoncé.

### 3. deepagents 0.7.49 : option `ignore_case` de `grep`

- **Sujet** : 2 (écosystème LangGraph) et 3 (outils d'agent). **Ce que ça change pour moi** : un agent deepagents peut chercher un terme dans des documents sans connaître la casse, au lieu de rater des résultats ou de multiplier les appels. Un backend maison écrit avant l'option ne casse pas : il ne propose simplement pas l'option. **Effort** : ~15 min (mise à jour, plus `ignore_case` dans la signature d'un backend maison).
- **Source** : https://github.com/langchain-ai/deepagents/blob/main/libs/deepagents/CHANGELOG.md, section `0.7.47` (2026-12-09) : « Added an `ignore_case` option to `grep` (#8167) ». Version testée : 0.7.49 (dernière), dont la section indique seulement des minimums de dépendances relevés (`langgraph >=1.3.2`, `langsmith >=0.16.11`). Docstring de `BackendProtocol.grep` (0.7.49) : « Match `pattern` case-insensitively, still as a literal string. Backends written before this option was added don't accept it. The middleware and `CompositeBackend` search those backends case-sensitively instead. » Dates vérifiées sur PyPI : 0.7.47 publiée le 2026-12-09T16:19:28Z, 0.7.49 le 2026-12-10T20:29:15Z, 0.7.46 (témoin) le 2026-12-07T00:36:58Z.
- **Prérequis** : `uv venv -p 3.12 v<v> && uv pip install -p v<v>/bin/python deepagents==<v>` pour 0.7.46 et 0.7.49 dans `/tmp/veille-work-2026-12-11/da/`. `data/notes.txt` contient 5 lignes : `Erreur TODO ici`, `erreur todo minuscule`, `AXB littéral`, `Été accentué`, `été minuscule`. `scripts/grep_case.py` appelle `FilesystemBackend(root_dir=data, virtual_mode=True).grep(...)`, puis l'outil `grep` de `FilesystemMiddleware`, par sa fonction et avec un `ToolRuntime` minimal. Il refait l'essai avec un backend `Ancien` dont `grep` n'a pas `ignore_case`. `norg/` est un dossier vide qui sert de PATH sans ripgrep.

```
$ cd /tmp/veille-work-2026-12-11/da && env -i PATH=/usr/bin:/bin HOME=/tmp/veille-work-2026-12-11/da v0.7.46/bin/python -I scripts/grep_case.py /tmp/veille-work-2026-12-11/da/data
[exit=0]
deepagents 0.7.46
signature grep: False
'todo' sensible: erreur=None lignes=['erreur todo minuscule']
'todo' ignore_case: EXCEPTION TypeError: FilesystemBackend.grep() got an unexpected keyword argument 'ignore_case'
'a.b' ignore_case (littéral, pas regex): EXCEPTION TypeError: FilesystemBackend.grep() got an unexpected keyword argument 'ignore_case'
'axb' ignore_case: EXCEPTION TypeError: FilesystemBackend.grep() got an unexpected keyword argument 'ignore_case'
'été' ignore_case (non ASCII): EXCEPTION TypeError: FilesystemBackend.grep() got an unexpected keyword argument 'ignore_case'
schema outil grep: champs = ['glob', 'max_count', 'output_mode', 'path', 'pattern']
outil grep (func) TODO ignore_case=True si le schema le propose, sinon sans -> ToolMessage(content='/notes.txt:\n  1: Erreur TODO ici', name='grep', id='lc_85c0b968-6e51-435a-b8cd-bd89d183a835', tool_call_id='call_1')
backend ancien: champs = ['glob', 'max_count', 'output_mode', 'path', 'pattern']
backend ancien -> EXCEPTION TypeError FilesystemMiddleware._create_grep_tool.<locals>.sync_grep() got an unexpected keyword argument 'ignore_case'

$ cd /tmp/veille-work-2026-12-11/da && env -i PATH=/usr/bin:/bin HOME=/tmp/veille-work-2026-12-11/da v0.7.49/bin/python -I scripts/grep_case.py /tmp/veille-work-2026-12-11/da/data
[exit=0]
Ancien.grep does not accept ignore_case; searching case-sensitively.
deepagents 0.7.49
signature grep: True
'todo' sensible: erreur=None lignes=['erreur todo minuscule']
'todo' ignore_case: erreur=None lignes=['Erreur TODO ici', 'erreur todo minuscule']
'a.b' ignore_case (littéral, pas regex): erreur=None lignes=[]
'axb' ignore_case: erreur=None lignes=['AXB littéral']
'été' ignore_case (non ASCII): erreur=None lignes=['Été accentué', 'été minuscule']
schema outil grep: champs = ['glob', 'ignore_case', 'max_count', 'output_mode', 'path', 'pattern']
outil grep (func) TODO ignore_case=True si le schema le propose, sinon sans -> ToolMessage(content='/notes.txt:\n  1: Erreur TODO ici\n  2: erreur todo minuscule', name='grep', id='lc_084d297f-0786-41eb-9ec8-28cfdec4d0f1', tool_call_id='call_1')
backend ancien: champs = ['glob', 'max_count', 'output_mode', 'path', 'pattern']
backend ancien, outil (func) todo ignore_case=True -> ToolMessage(content='/notes.txt:\n  2: erreur todo minuscule', name='grep', id='lc_bb3dda67-9567-4957-9c94-69ec55ae8f8d', tool_call_id='call_1')
```

Sans ripgrep, avec le repli Python (lignes du schéma et du backend ancien filtrées) :

```
$ cd /tmp/veille-work-2026-12-11/da && env -i PATH=/tmp/veille-work-2026-12-11/da/norg HOME=/tmp/veille-work-2026-12-11/da v0.7.49/bin/python -I scripts/grep_case.py /tmp/veille-work-2026-12-11/da/data 2>&1 | grep -vE 'schema|backend ancien'
[exit=0]
Ancien.grep does not accept ignore_case; searching case-sensitively.
deepagents 0.7.49
signature grep: True
'todo' sensible: erreur=None lignes=['erreur todo minuscule']
'todo' ignore_case: erreur=None lignes=['Erreur TODO ici', 'erreur todo minuscule']
'a.b' ignore_case (littéral, pas regex): erreur=None lignes=[]
'axb' ignore_case: erreur=None lignes=['AXB littéral']
'été' ignore_case (non ASCII): erreur=None lignes=['Été accentué', 'été minuscule']

$ cd /tmp/veille-work-2026-12-11/da && env -i PATH=/usr/bin:/bin HOME=/tmp/veille-work-2026-12-11/da v0.7.49/bin/python -I -c 'from deepagents.backends.filesystem import _resolve_ripgrep_path as r; print("rg =", r())'
[exit=0]
rg = /usr/bin/rg

$ cd /tmp/veille-work-2026-12-11/da && env -i PATH=/tmp/veille-work-2026-12-11/da/norg HOME=/tmp/veille-work-2026-12-11/da v0.7.49/bin/python -I -c 'from deepagents.backends.filesystem import _resolve_ripgrep_path as r; print("rg =", r())'
[exit=0]
rg = None
```

(Premier essai par `tool.invoke(...)` sans runtime : `TypeError … missing 1 required positional argument: 'runtime'` dans les deux versions. Remplacé par l'appel de `tool.func(..., runtime=ToolRuntime(...))`.)

| Affirmation (CHANGELOG 0.7.47 et docstring 0.7.49) | Étiquette | Preuve |
|---|---|---|
| `grep` accepte une option `ignore_case` | **VÉRIFIÉ** | 0.7.46 : `TypeError` ; 0.7.49 : `TODO` et `todo` trouvés, avec ripgrep et avec le repli Python |
| Le motif reste une chaîne littérale | **VÉRIFIÉ** | `a.b` ne trouve pas `AXB` ; `axb` le trouve |
| Insensible à la casse hors ASCII (non documenté) | constat | `été` trouve `Été` et `été`, avec et sans ripgrep |
| L'option est proposée au modèle dans l'outil `grep` | **VÉRIFIÉ** | champ `ignore_case` dans le schéma en 0.7.49, absent en 0.7.46 |
| Backend écrit avant l'option : le middleware cherche en tenant compte de la casse | **VÉRIFIÉ** | schéma sans `ignore_case` ; appel forcé avec `ignore_case=True` → seule `erreur todo minuscule`, message `Ancien.grep does not accept ignore_case; searching case-sensitively.` (en 0.7.46 : `TypeError`) |
| Même repli via `CompositeBackend` | **NON VÉRIFIÉ** | non testé |

**Verdict : PASS.** L'option marche sur les deux moteurs de recherche. Un backend ancien n'est pas cassé : il reste sensible à la casse, avec un message dans le log.

---

## Radar (NON TESTÉ)

- **anthropic (SDK Python) 2.19.0 et 2.20.0** — `NON TESTÉ`. Publiées sur PyPI le 2026-12-09T18:49:56Z et le 2026-12-10T18:10:38Z. D'après la section 2.19.0 de https://github.com/anthropics/anthropic-sdk-python/blob/main/CHANGELOG.md : outils asynchrones (`wait_20261101`, `capabilities.async_tools`), `async_tools` et `permission_policy` sur les outils personnalisés des Managed Agents. 2.20.0 : filtres par Project dans les rapports d'usage et de coût (Admin API). Ce sont des ajouts d'API qu'on ne peut tester qu'avec une vraie clé. Sujets 1 et 5.
- **Claude Agent SDK Python 0.2.191** — `NON TESTÉ`. Publiée sur PyPI le 2026-12-10T16:56:22Z. Le `CHANGELOG.md` de la branche `main` s'arrête à 0.2.178 : contenu et version de CLI embarquée NON VÉRIFIÉS.
- **LangGraph 1.3.1 et 1.3.2** — `NON TESTÉ`. Publiées sur PyPI le 2026-12-10T01:27:57Z et le 2026-12-10T17:47:57Z ; `pyproject.toml` de `main` à 1.3.2. Notes de version illisibles ici (API GitHub refusée, pages de release en 403). deepagents 0.7.49 exige désormais `langgraph>=1.3.2`. Sujet 2.
- **OpenAI Agents SDK (Python) 0.27.0** — `NON TESTÉ`. Publiée sur PyPI le 2026-12-09T18:31:07Z. Notes non lues (même blocage GitHub). Sujet 5 (concurrent).
- **Codex CLI 0.177.0** — `NON TESTÉ`. Paquets de plateforme `@openai/codex` 0.177.0 publiés sur npm le 2026-12-11 vers 00:43–00:48Z. Notes non lues. Sujet 5.

## Limites

- **Pas de GPU** : aucun test de performance ni d'inférence (sujet 7 sans élément cette semaine).
- **Pas de vraie API** : tout passe par de faux endpoints locaux. Le comportement côté modèle (les Managed Agents, les outils asynchrones de l'API) n'est pas testé.
- **Accès GitHub** : API refusée pour LangGraph, deepagents et openai-agents, et pages HTML des releases en 403. Le Radar de ces projets se limite aux dates des registres.
- **Claude Code 2.1.345** : le changelog compte plus de 70 entrées ; seules deux sont testées. Le mode auto, le sandbox (`autoAllowBashIfSandboxed`), les hooks `async` en code 2 et le correctif « subagents in a scheduled task » ne sont pas testés. Les hooks de permission ne sont pas couverts.
- **Root** : la CLI refuse `bypassPermissions` en root sur cette machine ; le test SDK utilise `allowedTools`.
- **Horloge** : durées tirées de `date -u` sur la machine.

## Sources

- https://github.com/anthropics/claude-code/blob/main/CHANGELOG.md — section 2.1.345 ; npm `@anthropic-ai/claude-code` 2.1.345 : 2026-12-10T19:01:30Z ; 2.1.341 : 2026-12-09T18:20:46Z ; 2.1.326 : 2026-11-16T18:43:39Z.
- https://github.com/anthropics/claude-agent-sdk-typescript/blob/main/CHANGELOG.md — section 0.3.345 ; npm `@anthropic-ai/claude-agent-sdk` 0.3.345 : 2026-12-10T19:03:29Z ; 0.3.341 : 2026-12-09T18:21:44Z.
- https://github.com/langchain-ai/deepagents/blob/main/libs/deepagents/CHANGELOG.md — sections 0.7.47 (2026-12-09) et 0.7.49 (2026-12-10) ; https://pypi.org/project/deepagents/0.7.49/ : 2026-12-10T20:29:15Z.
- https://github.com/anthropics/anthropic-sdk-python/blob/main/CHANGELOG.md — sections 2.19.0 (2026-12-09) et 2.20.0 (2026-12-10) ; https://pypi.org/project/anthropic/2.20.0/.
- https://pypi.org/project/claude-agent-sdk/0.2.191/ — 2026-12-10T16:56:22Z.
- https://pypi.org/project/langgraph/1.3.2/ — 2026-12-10T17:47:57Z ; 1.3.1 : 2026-12-10T01:27:57Z.
- https://pypi.org/project/openai-agents/0.27.0/ — 2026-12-09T18:31:07Z.
- https://www.npmjs.com/package/@openai/codex — 0.177.0, 2026-12-11.
- https://github.com/NousResearch/hermes-agent — dernier tag `v0.23.6` (`git ls-remote --tags`, 2026-12-11), déjà testé.
