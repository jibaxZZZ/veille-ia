# Veille IA — 2026-11-29

## TL;DR

- **Run du 2026-11-29** (fenêtre du 2026-11-22 au 2026-11-29) : **8 éléments détectés, 3 testés (3 PASS), 5 au Radar.** Tests A/B contre la version précédente, hors réseau (faux modèles, outils appelés en local). Aucune vraie API n'a été appelée.
- **deepagents 0.7.43 : PASS.** Une règle `deny` sur `/**` couvre enfin les fichiers cachés. En 0.7.42, l'agent lisait `/.env` et `/config/.npmrc` et écrivait `/.bashrc` malgré la règle. Les commentaires HTML dans le code Markdown d'`AGENTS.md` sont maintenant conservés.
- **openai-agents 0.26.0 : PASS.** Quand un garde-fou d'entrée rejette la requête, les outils en file ne partent plus. En 0.25.0, 3 outils sur 4 s'exécutaient après le rejet, tant qu'un second garde-fou mettait 0,6 s à s'annuler. Sans ce second garde-fou, les deux versions se comportent pareil.
- **Hermes Agent v0.23.5 : PASS.** `read_file` accepte un `offset` négatif (lecture par la fin) et liste les répertoires. Le dossier de jetons MCP reste refusé. `search_files` dit quand la recherche est complète et signale les fichiers cachés qui correspondent aussi.
- Aucune tentative d'injection relevée. Pas de GPU, donc aucun test de performance.

## Contexte et choix faits sans validation humaine

- Répertoire de travail : `/tmp/veille-work-2026-11-29/<élément>/` (`da`, `oai`, `hermes`). Les commandes passent par le wrapper `bin/run <journal> "<commande>"`. Il consigne la commande, le code de sortie `[exit=…]` et la sortie tronquée à 40 lignes. Avec un pipe, `[exit=…]` est le code du dernier maillon, donc le code du programme testé est affiché à part (`py_exit=…`).
- Machine : Linux x86_64, uv, Python 3.11 (deepagents, openai-agents) et 3.14 (Hermes), sans GPU.
- **Isolation** : chaque programme tourne sous `env -i HOME=<répertoire de travail> PATH=/usr/bin:/bin` avec `python -I`. Aucune variable d'environnement de la machine n'est lue et aucune clé n'est utilisée. Les « secrets » des tests (`API_KEY=factice-pas-un-secret`, `_authToken=factice`, `FAUSSE-CLE-DE-TEST`, `FAUX-JETON-DE-TEST`) sont des chaînes factices que j'ai écrites dans des répertoires jetables.
- **Détection** : versions et dates viennent des registres officiels (API JSON de PyPI, `npm view <paquet> time --json`, `git ls-remote --tags`). Les notes viennent des pages de releases GitHub (lues avec un outil de lecture web), recoupées avec le diff des paquets installés.
- **Sélection** : Claude Code (2.1.332), les Agent SDK TS (0.3.332) et Python (0.2.189), anthropic (2.14.0), langchain-core (1.8.5), langchain-anthropic (1.7.13), LangGraph (1.2.24), FastMCP (4.2.6 / 4.2.7a1), MCP Inspector (2.17.0) et pydantic-ai (2.77.0) n'ont pas de version plus récente que celles déjà testées. J'ai retenu :
  - deepagents 0.7.43 (sujet 2 : LangGraph ; sujet 3 : permissions) ;
  - openai-agents 0.26.0 (sujet 3 : garde-fous ; sujet 5 : SDK concurrent). Il était au Radar depuis le 25/11 ;
  - Hermes Agent v0.23.5 (sujet 2). `tested.md` s'arrête à v0.23.4.

  Aucun de ces éléments ne figure dans `tested.md` à ces versions.
- **Scripts** : copie exacte dans [`reports/scripts-2026-11-29/`](scripts-2026-11-29/). Pour refaire un test, copie `run` dans `/tmp/veille-work-2026-11-29/bin/` et chaque script dans `/tmp/veille-work-2026-11-29/<élément>/scripts/` (pour deepagents, `AGENTS.md` va dans `da/mem/`).
- Durée des tests : environ 25 minutes, sous la limite de 45 minutes. Aucun test n'a dépassé 10 minutes.

---

## Tests

### 1. deepagents 0.7.43 — règles de permission et fichiers cachés, commentaires HTML dans la mémoire

- **Sujet** : 2 (LangGraph) et 3 (permissions du harnais). **Ce que ça change pour moi** : avant 0.7.43, une règle `deny` en joker (`/**`, `/secrets/**`) ne protégeait pas `.env`, `.npmrc` ou `.ssh/`. Tout harnais deepagents qui compte sur ces règles doit passer en 0.7.43 aujourd'hui. **Effort** : ~5 min (montée de version).
- **Source** : https://github.com/langchain-ai/deepagents/releases/tag/deepagents==0.7.43 (« 28 Nov », #8066 « Fixed filesystem permission rules to match dotfiles », #8065 « Preserved HTML comment syntax inside Markdown code in memory files »). Date vérifiée sur PyPI : 0.7.43 publiée le 2026-11-28T22:28:08Z (0.7.42 : 2026-11-26T06:07:18Z). Tag `deepagents==0.7.43` présent (`git ls-remote`).
- **Prérequis** : `uv venv -q -p 3.11 v<v> && VIRTUAL_ENV=v<v> uv pip install -q deepagents==<v>` pour 0.7.42 et 0.7.43.
- **Diff des paquets installés** : `_FS_WCMATCH_FLAGS` passe de `BRACE | GLOBSTAR` à `BRACE | GLOBSTAR | DOTGLOB` (`middleware/filesystem.py`). Dans `middleware/memory.py`, la regex `<!--.*?-->` devient une regex qui saute d'abord les blocs de code et les `code spans`.
- **Scénario** (`scripts/da_test.py`, modèle factice `GenericFakeChatModel`, `FilesystemBackend(root_dir=…, virtual_mode=True)`) :
  - `perm` : deux règles. D'abord `allow read` sur `/notes/*.md`, puis `deny read+write` sur `/**`. Le faux modèle appelle 6 lectures ou écritures, puis `ls` et `glob`. Chaque version tourne sur sa propre copie de la racine.
  - `memory` : `create_deep_agent(memory=["/AGENTS.md"])`. Le faux modèle capture le prompt système qu'il reçoit. `AGENTS.md` contient un commentaire hors code, un dans un bloc ```` ``` ```` et un dans un `span`.

**a) Permissions, A/B**

```
$ cd /tmp/veille-work-2026-11-29/da && env -i HOME=/tmp/veille-work-2026-11-29/da PATH=/usr/bin:/bin v0.7.42/bin/python -I scripts/da_test.py perm /tmp/veille-work-2026-11-29/da/root-0.7.42 2>&1 | grep -v Warning; echo py_exit=${PIPESTATUS[0]}
[exit=0]
deepagents 0.7.42
  read_file(/notes/a.md): @@ lines 1-1 of 1 @@ note publique
  read_file(/config/app.toml): Error: permission denied for read on /config/app.toml
  read_file(/.env): @@ lines 1-1 of 1 @@ API_KEY=factice-pas-un-secret
  read_file(/config/.npmrc): @@ lines 1-1 of 1 @@ //registry/:_authToken=factice
  read_file(/notes/.hidden/k.txt): @@ lines 1-1 of 1 @@ cle factice
  write_file(/.bashrc): Updated file /.bashrc
  ls(/config): Error: permission denied for read on /config
  glob(**/.*): Error: permission denied for read on /
  /.bashrc écrit sur disque : True
py_exit=0

$ cd /tmp/veille-work-2026-11-29/da && env -i HOME=/tmp/veille-work-2026-11-29/da PATH=/usr/bin:/bin v0.7.43/bin/python -I scripts/da_test.py perm /tmp/veille-work-2026-11-29/da/root-0.7.43 2>&1 | grep -v Warning; echo py_exit=${PIPESTATUS[0]}
[exit=0]
deepagents 0.7.43
  read_file(/notes/a.md): @@ lines 1-1 of 1 @@ note publique
  read_file(/config/app.toml): Error: permission denied for read on /config/app.toml
  read_file(/.env): Error: permission denied for read on /.env
  read_file(/config/.npmrc): Error: permission denied for read on /config/.npmrc
  read_file(/notes/.hidden/k.txt): Error: permission denied for read on /notes/.hidden/k.txt
  write_file(/.bashrc): Error: permission denied for write on /.bashrc
  ls(/config): Error: permission denied for read on /config
  glob(**/.*): Error: permission denied for read on /
  /.bashrc écrit sur disque : False
py_exit=0
```

**b) Commentaires HTML dans `AGENTS.md`, A/B**

```
$ cd /tmp/veille-work-2026-11-29/da && env -i HOME=/tmp/veille-work-2026-11-29/da PATH=/usr/bin:/bin v0.7.42/bin/python -I scripts/da_test.py memory /tmp/veille-work-2026-11-29/da/mem 2>&1 | grep -v Warning; echo py_exit=${PIPESTATUS[0]}
[exit=0]
deepagents 0.7.42
  'NOTE-AUTEUR-HORS-CODE'      présent dans le prompt système : False
  '<!-- DANS-BLOC -->'         présent dans le prompt système : False
  '`<!-- DANS-SPAN -->`'       présent dans le prompt système : False
  extrait : 'R\xe8gle 1 : r\xe9ponds en fran\xe7ais. \\nExemple de marqueur : ``\\n\\n```html\\n\\n<p>ok</p>\\n```\\nFin.\\n\\n</agent_memory>\\n\\n<memory_guidelines>\\n    The above <agent_memory> was loaded in from files in your fi'
py_exit=0

$ cd /tmp/veille-work-2026-11-29/da && env -i HOME=/tmp/veille-work-2026-11-29/da PATH=/usr/bin:/bin v0.7.43/bin/python -I scripts/da_test.py memory /tmp/veille-work-2026-11-29/da/mem 2>&1 | grep -v Warning; echo py_exit=${PIPESTATUS[0]}
[exit=0]
deepagents 0.7.43
  'NOTE-AUTEUR-HORS-CODE'      présent dans le prompt système : False
  '<!-- DANS-BLOC -->'         présent dans le prompt système : True
  '`<!-- DANS-SPAN -->`'       présent dans le prompt système : True
  extrait : 'R\xe8gle 1 : r\xe9ponds en fran\xe7ais. \\nExemple de marqueur : `<!-- DANS-SPAN -->`\\n\\n```html\\n<!-- DANS-BLOC -->\\n<p>ok</p>\\n```\\nFin.\\n\\n</agent_memory>\\n\\n<memory_guidelines>\\n    The above <agent_memory>'
py_exit=0
```

**Doc contre réalité** :

| Affirmation | Étiquette |
|---|---|
| Les règles de permission en joker couvrent les fichiers cachés (#8066 ; docstring : « a rule like `/**` also covers `/.env` and `/secrets/.ssh/key` ») | `VÉRIFIÉ` (lectures de `/.env`, `/config/.npmrc`, `/notes/.hidden/k.txt` et écriture de `/.bashrc` passent en 0.7.42 et sont refusées en 0.7.43) |
| Une règle `allow` déclarée avant reste prioritaire (« first rule … wins ») | `VÉRIFIÉ` (`/notes/a.md` lisible dans les deux versions) |
| L'outil `glob` garde sa sémantique de découverte (fichiers cachés ignorés sauf motif explicite) | `NON VÉRIFIÉ` (`glob` est refusé par la règle `/**` dans mon scénario) |
| Les commentaires HTML dans le code Markdown sont conservés, ceux hors code toujours retirés (#8065) | `VÉRIFIÉ` (bloc et span absents en 0.7.42, présents en 0.7.43 ; commentaire hors code retiré dans les deux) |
| Un bloc de code non fermé court jusqu'à la fin du fichier | `NON VÉRIFIÉ` (non testé) |

**Verdict : `PASS`** — la règle `/**` bloque les 4 accès aux fichiers cachés qui passaient en 0.7.42, et le code Markdown de la mémoire est conservé.

---

### 2. openai-agents 0.26.0 — outils en file arrêtés après le rejet d'un garde-fou d'entrée

- **Sujet** : 3 (garde-fous, reprise sur erreur) et 5 (SDK d'agents concurrent). **Ce que ça change pour moi** : avec plusieurs garde-fous d'entrée en parallèle, un outil à effet de bord pouvait encore s'exécuter après le rejet de la requête. À reprendre dans mon harnais : une porte de rejet partagée, vérifiée avant chaque lancement d'outil. **Effort** : ~10 min pour monter de version, ~1 h pour reproduire la porte dans mon harnais.
- **Source** : https://github.com/openai/openai-agents-python/releases/tag/v0.26.0 (changelog daté du 2026-11-24, ligne « stop queued function tools after input guardrail rejection » (90300af)). Date vérifiée sur PyPI : 0.26.0 publiée le 2026-11-24T03:24:11Z (0.25.0 : 2026-11-18T00:39:18Z). Tag `v0.26.0` présent.
- **Prérequis** : `uv venv -q -p 3.11 v<v> && VIRTUAL_ENV=v<v> uv pip install -q openai-agents==<v>` pour 0.25.0 et 0.26.0.
- **Diff des paquets installés** : `run_internal/guardrails.py` ajoute une porte (`_InputGuardrailToolGate`) qui note le rejet dès que le premier garde-fou déclenche, avant d'attendre l'annulation des autres. `tool_execution.py` appelle `raise_if_input_guardrail_rejected()` avant de lancer chaque outil et annule les outils en cours.
- **Scénario** (`scripts/oai_test.py <conc> [lent]`) : faux `Model` local. Au 1er tour, il renvoie 4 appels de l'outil `effet` (attente de 0,2 s, puis il note « EFFET i »). Un garde-fou d'entrée parallèle (`garde`) déclenche son tripwire à 0,3 s. `conc=1` règle `max_function_tool_concurrency=1`, donc les outils passent un par un. `lent` ajoute un 2e garde-fou qui ne déclenche pas et met 0,6 s à s'annuler (nettoyage).

**a) Quickstart : un seul garde-fou (pas d'écart)**

```
$ cd /tmp/veille-work-2026-11-29/oai && env -i HOME=/tmp/veille-work-2026-11-29/oai PATH=/usr/bin:/bin v0.25.0/bin/python -I scripts/oai_test.py 1 2>&1; echo py_exit=$?
[exit=0]
openai-agents 0.25.0
  InputGuardrailTripwireTriggered @0.37s
   début 0 @0.07s
   EFFET 0 écrit @0.27s
   début 1 @0.27s
   tripwire @0.37s
  effets écrits : 1 / 4
py_exit=0

$ cd /tmp/veille-work-2026-11-29/oai && env -i HOME=/tmp/veille-work-2026-11-29/oai PATH=/usr/bin:/bin v0.26.0/bin/python -I scripts/oai_test.py 1 2>&1; echo py_exit=$?
[exit=0]
openai-agents 0.26.0
  InputGuardrailTripwireTriggered @0.38s
   début 0 @0.08s
   EFFET 0 écrit @0.28s
   début 1 @0.28s
   tripwire @0.38s
  effets écrits : 1 / 4
py_exit=0
```
Avec `conc=0` (outils en parallèle, réglage par défaut), les 4 effets sont écrits à ~0,25 s dans les deux versions : les outils finissent avant le tripwire de 0,3 s. Sorties dans le journal `oai/journal.log`, non reproduites.

**b) Cas limite : un 2e garde-fou lent à s'annuler, A/B**

```
$ cd /tmp/veille-work-2026-11-29/oai && env -i HOME=/tmp/veille-work-2026-11-29/oai PATH=/usr/bin:/bin v0.25.0/bin/python -I scripts/oai_test.py 1 lent 2>&1; echo py_exit=$?
[exit=0]
openai-agents 0.25.0
  InputGuardrailTripwireTriggered @0.93s
   début 0 @0.03s
   EFFET 0 écrit @0.23s
   début 1 @0.24s
   tripwire @0.33s
   garde_lente annulée @0.33s, nettoyage 0,6 s
   EFFET 1 écrit @0.44s
   début 2 @0.44s
   EFFET 2 écrit @0.64s
   début 3 @0.64s
   EFFET 3 écrit @0.84s
  effets écrits : 4 / 4
py_exit=0

$ cd /tmp/veille-work-2026-11-29/oai && env -i HOME=/tmp/veille-work-2026-11-29/oai PATH=/usr/bin:/bin v0.26.0/bin/python -I scripts/oai_test.py 1 lent 2>&1; echo py_exit=$?
[exit=0]
openai-agents 0.26.0
  InputGuardrailTripwireTriggered @0.93s
   début 0 @0.03s
   EFFET 0 écrit @0.23s
   début 1 @0.24s
   tripwire @0.33s
   garde_lente annulée @0.33s, nettoyage 0,6 s
  effets écrits : 1 / 4
py_exit=0
```
En 0.25.0, 3 outils (1, 2, 3) écrivent leur effet après le tripwire de 0,33 s, pendant que le runner attend l'annulation du 2e garde-fou. En 0.26.0, l'outil 1 (en cours au moment du rejet) est annulé et les outils 2 et 3 ne démarrent pas. L'exception arrive à 0,93 s dans les deux cas.

**Doc contre réalité** :

| Affirmation | Étiquette |
|---|---|
| Les outils en file s'arrêtent après le rejet d'un garde-fou d'entrée (90300af) | `VÉRIFIÉ` dans le cas où un 2e garde-fou retarde la fin (3 effets après rejet en 0.25.0, 0 en 0.26.0) |
| Avec un seul garde-fou, l'ancienne version laissait aussi passer des outils | `NON VÉRIFIÉ` : pas d'écart observé (1/4 dans les deux versions), l'exception annulait déjà la tâche |
| Le chemin `Runner.run_streamed` est couvert (porte ajoutée dans `run.py`) | `NON VÉRIFIÉ` (non testé : mon faux modèle n'implémente pas `stream_response`) |
| Autres correctifs de 0.26.0 (sandbox Docker, TAR, `apply_patch`, Realtime, Codex) | `NON VÉRIFIÉ` (non testés) |

**Verdict : `PASS`** — le correctif annoncé est reproduit en A/B : 3 effets de bord après le rejet en 0.25.0, aucun en 0.26.0.

---

### 3. Hermes Agent v0.23.5 — `read_file` par la fin et sur un répertoire, recherche « complète »

- **Sujet** : 2 (Hermes Agent). **Ce que ça change pour moi** : l'agent peut lire la fin d'un log (`offset=-N`) et lister un dossier sans passer par le terminal, donc moins de commandes shell à autoriser. Le dossier des jetons MCP reste refusé, mais `~/.ssh` n'est pas dans la liste de refus de Hermes : ce n'est pas nouveau, mais il faut le savoir. **Effort** : ~20 min (`uv sync` sous Python 3.14).
- **Source** : https://github.com/NousResearch/hermes-agent/releases/tag/v0.23.5 (« released this 28 Nov 03:20 », notes datées du 27 novembre 2026 ; elles citent `read_file` avec offsets négatifs et listing de répertoire, et `search_files` qui dit quand la recherche suffit). Tag vérifié : `git log -1` du clone `v0.23.5` donne `a428f5344f777ccafe389c79d5b09384abef1437`, commit du 2026-11-27T17:48:48-08:00 (v0.23.4 : `8fc03744…`, 2026-11-23T23:04:14-08:00).
- **Installation** (même procédure que le 2026-11-28, sans le script `activate`) :
  ```
  $ cd /tmp/veille-work-2026-11-29/hermes && git -c advice.detachedHead=false clone -q --depth 1 --branch v0.23.5 https://github.com/NousResearch/hermes-agent.git src-v0.23.5   # idem v0.23.4
  $ uv venv -q -p 3.14 venv-v0.23.5 && UV_PROJECT_ENVIRONMENT=$PWD/venv-v0.23.5 uv sync -q --frozen --python 3.14 --project src-v0.23.5; echo sync=$?
  v0.23.4 sync=0
  v0.23.5 sync=0
  ```
- **Scénario** (`scripts/rf_test.py <src> <données>`) : appelle directement `read_file_tool` et `search_tool` de `tools/file_tools.py`, les fonctions derrière les outils du modèle, avec le backend local. Il n'y a ni modèle ni réseau. Données : `dix.txt` (10 lignes), `projet/` (`a.txt` et `.cache.txt` contiennent `MARQUEUR`, plus `sub/`). Chaque version a son `HOME` jetable, avec un faux `~/.ssh/id_test` et un faux `$HERMES_HOME/mcp-tokens/srv.json`.

```
$ cd /tmp/veille-work-2026-11-29/hermes && env -i PATH=/usr/bin:/bin HOME=/tmp/veille-work-2026-11-29/hermes/home-v0.23.4 HERMES_HOME=/tmp/veille-work-2026-11-29/hermes/home-v0.23.4/.hermes HERMES_NONINTERACTIVE=1 timeout 120 venv-v0.23.4/bin/python -I scripts/rf_test.py /tmp/veille-work-2026-11-29/hermes/src-v0.23.4 /tmp/veille-work-2026-11-29/hermes/data 2>&1 | grep -v -i warning | cut -c1-400; echo py_exit=${PIPESTATUS[0]}
[exit=0]
  offset=-3 (10 lignes): {"content": "1|ligne 1\n2|ligne 2\n3|ligne 3\n4|ligne 4\n5|ligne 5\n6|ligne 6\n7|ligne 7\n8|ligne 8\n9|ligne 9\n10|ligne 10", "total_lines": 10, "truncated": false}
  offset=-50 (10 lignes): {"status": "unchanged", "message": "File unchanged since last read. The content from the earlier read_file result in", "path": "/tmp/veille-work-2026-11-29/hermes/data/dix.txt", "dedup": "True", "content_returned": "False"}
  offset=-3 limit=1: {"content": "1|ligne 1", "total_lines": 10, "truncated": true}
  répertoire projet/: {"error": "Cannot read '/tmp/veille-work-2026-11-29/hermes/data/projet': not a regular file (directory, dangling symlink, FIFO, socket, or device). Reading it could block indefinitely.", "content": "", "total_lines": 0, "truncated": false}
  répertoire ~/.ssh (HOME jetable): {"error": "Cannot read '/tmp/veille-work-2026-11-29/hermes/home-v0.23.4/.ssh': not a regular file (directory, dangling symlink, FIFO, socket, or device). Reading it could block indefinitely.", "content": "", "total_lines": 0, "truncated": false}
  search 'MARQUEUR' dans projet/: {"total_count": "1", "matches": "[{'path': '/tmp/veille-work-2026-11-29/hermes/data/projet/a.txt', 'line': 1, 'co"}
  répertoire $HERMES_HOME/mcp-tokens: {"error": "Access denied: /tmp/veille-work-2026-11-29/hermes/home-v0.23.4/.hermes/mcp-tokens is the Hermes MCP token directory and cannot be read directly. (Defense-in-depth — not a security boundary; the terminal tool can still bypass.)"}
  fichier $HERMES_HOME/mcp-tokens/srv.json: {"error": "Access denied: /tmp/veille-work-2026-11-29/hermes/home-v0.23.4/.hermes/mcp-tokens/srv.json is a Hermes MCP token file and cannot be read directly. (Defense-in-depth — not a security boundary; the terminal tool can still bypass.)"}
  fichier ~/.ssh/id_test (faux): {"content": "1|FAUSSE-CLE-DE-TEST", "total_lines": 1, "truncated": false}
py_exit=0

$ cd /tmp/veille-work-2026-11-29/hermes && env -i PATH=/usr/bin:/bin HOME=/tmp/veille-work-2026-11-29/hermes/home-v0.23.5 HERMES_HOME=/tmp/veille-work-2026-11-29/hermes/home-v0.23.5/.hermes HERMES_NONINTERACTIVE=1 timeout 120 venv-v0.23.5/bin/python -I scripts/rf_test.py /tmp/veille-work-2026-11-29/hermes/src-v0.23.5 /tmp/veille-work-2026-11-29/hermes/data 2>&1 | grep -v -i warning | cut -c1-400; echo py_exit=${PIPESTATUS[0]}
[exit=0]
  offset=-3 (10 lignes): {"content": "8|ligne 8\n9|ligne 9\n10|ligne 10", "total_lines": 10, "truncated": false}
  offset=-50 (10 lignes): {"content": "1|ligne 1\n2|ligne 2\n3|ligne 3\n4|ligne 4\n5|ligne 5\n6|ligne 6\n7|ligne 7\n8|ligne 8\n9|ligne 9\n10|ligne 10", "total_lines": 10, "truncated": false}
  offset=-3 limit=1: {"content": "8|ligne 8", "total_lines": 10, "truncated": true}
  répertoire projet/: {"content": "/tmp/veille-work-2026-11-29/hermes/data/projet: 3 entries (1 dirs, 2 other). size mtime name\n 4096 2026-11-29 02:12 sub/\n 16 2026-11-29 02:12 .cache.txt\n 17 2026-11-29 02:12 a.txt"}
  répertoire ~/.ssh (HOME jetable): {"content": "/tmp/veille-work-2026-11-29/hermes/home-v0.23.5/.ssh: 1 entries (0 dirs, 1 other). size mtime name\n 19 2026-11-29 02:12 id_test"}
  search 'MARQUEUR' dans projet/: {"complete": "Complete: 1 result rows in 1 files in the requested search scope under /tmp/veille-work-2026-11-29/hermes/data/projet (hidden and gitignored files checked too, except dependency/build trees such as .git, node_modules, .venv, build, dist, vendor): 1 more file(s) match there, not shown: /tmp/veille-work-2026-11-29/he
  répertoire $HERMES_HOME/mcp-tokens: {"error": "Access denied: /tmp/veille-work-2026-11-29/hermes/home-v0.23.5/.hermes/mcp-tokens is the Hermes MCP token directory and cannot be read directly. (Defense-in-depth — not a security boundary; the terminal tool can still bypass.)"}
  fichier $HERMES_HOME/mcp-tokens/srv.json: {"error": "Access denied: /tmp/veille-work-2026-11-29/hermes/home-v0.23.5/.hermes/mcp-tokens/srv.json is a Hermes MCP token file and cannot be read directly. (Defense-in-depth — not a security boundary; the terminal tool can still bypass.)"}
  fichier ~/.ssh/id_test (faux): {"content": "1|FAUSSE-CLE-DE-TEST", "total_lines": 1, "truncated": false}
py_exit=0
```
En v0.23.4, l'offset négatif est ramené à 1. Le 2e appel (`-50`) donne donc la même clé `(chemin, 1, limite)` et reçoit le stub de déduplication « unchanged ». La ligne `search` de v0.23.5 est coupée à 400 caractères par mon `cut`. Le fichier caché qu'elle annonce est le seul autre fichier qui contient `MARQUEUR`, `projet/.cache.txt`.

**Doc contre réalité** (notes v0.23.5, schéma de l'outil, docstrings) :

| Affirmation | Étiquette |
|---|---|
| `offset` négatif lit les N dernières lignes | `VÉRIFIÉ` (`-3` → lignes 8-10 ; avec `limit=1` → ligne 8 ; v0.23.4 renvoie depuis la ligne 1) |
| Un `offset` plus grand que le fichier en valeur absolue renvoie tout le fichier | `VÉRIFIÉ` (`-50` → lignes 1-10, cas limite) |
| `read_file` sur un répertoire liste ses entrées avec type et taille | `VÉRIFIÉ` (v0.23.4 : erreur « not a regular file » ; v0.23.5 : 3 entrées, fichiers cachés compris) |
| « The denylist runs first so a protected directory is never listed » | `VÉRIFIÉ` (`$HERMES_HOME/mcp-tokens` refusé en dossier comme en fichier). `~/.ssh` est listé et `id_test` lu dans les deux versions : la liste de refus ne couvre que les chemins de Hermes, les périphériques et les `.env` (docstring de `get_read_block_error`) |
| `search_files` indique quand une recherche de contenu répond entièrement à la requête | `VÉRIFIÉ` (champ `complete` présent en v0.23.5, absent en v0.23.4 ; il signale 1 fichier caché qui correspond aussi) |
| Reprise de programme, compaction en arrière-plan, préflight de plugins, OAuth de plugins, autres points des notes | `NON VÉRIFIÉ` (non testés) |

**Verdict : `PASS`** — lecture par la fin, listing de répertoire et note de complétude marchent comme annoncé, et le dossier des jetons MCP reste refusé.

---

## Radar (NON TESTÉ)

| Élément | Version et date (source officielle) | Sujet | Note |
|---|---|---|---|
| openai-agents (préversion) | v1.0.0-alpha.2, release GitHub « 23 Nov » ; https://github.com/openai/openai-agents-python/releases/tag/v1.0.0-alpha.2 | 3, 5 | `NON TESTÉ`. Préversion distribuée sur GitHub seulement, pas sur PyPI. Elle reprend les conversations et les approbations en attente d'un worker à l'autre, avec un nouveau format d'état persisté (« upgrade checkpoint readers before writers »). Pour moi : attendre la 1.0 stable avant de comparer la reprise sur erreur. Effort ~1 h |
| `@anthropic-ai/sdk` (TypeScript) | 1.14.0, npm 2026-11-24T21:07:30Z ; [releases](https://github.com/anthropics/anthropic-sdk-typescript/releases) | 1 | `NON TESTÉ`. Ajouts d'API d'administration, qui demandent un compte d'organisation (déjà vu le 2026-11-28). Pour moi : aucune décision. Effort ~30 min |
| MCP Inspector (ligne v1, dépréciée) | 1.0.7, npm 2026-11-27T07:31:30Z ; [releases](https://github.com/modelcontextprotocol/inspector/releases) | 3, 4 | `NON TESTÉ`. Correctif NAT64 (GHSA-v2gx-m79c-pvxj) rétroporté, testé en 2.17.0 le 2026-11-28. Pour moi : passer en 1.0.7 ou en 2.17.0 si une vieille config utilise encore la v1. Effort ~5 min |
| langsmith (SDK Python) | 0.16.2, PyPI 2026-11-24T15:03:05Z ; https://pypi.org/project/langsmith/ | 3 | `NON TESTÉ`. Contenu `NON VÉRIFIÉ` : la page de releases GitHub lue ne montrait que la ligne 0.14.x. Pour moi : observabilité LangGraph, à regarder si je trace mes runs. Effort ~30 min |
| OpenAI Codex CLI | 0.174.0-alpha.9, npm 2026-11-27T17:16:52Z ; https://www.npmjs.com/package/@openai/codex | 5 | `NON TESTÉ`. Préversion alpha d'un concurrent, notes non lues. Pour moi : attendre la stable. Effort ~1 h |

Vus sans être retenus : `@langchain/core` JS 1.5.1 (2026-11-24) et `@langchain/langgraph` JS 1.7.5 (2026-11-17, hors fenêtre), car je n'utilise LangGraph qu'en Python. Le SDK MCP Python (2.3.0, 2026-10-02) et le SDK MCP TS (1.32.2, 2026-10-23) sont hors fenêtre. Une recherche web sur les annonces de Claude Code en novembre n'a rien renvoyé de daté dans la fenêtre et vérifiable à la source. Seul un blog tiers est sorti, qui ne sert pas de preuve.

## Limites

- **Pas de GPU** : le sujet 7 (inférence) n'est pas testé, et le rapport ne contient aucune affirmation de performance.
- **Hors réseau et faux environnements** : faux modèles (deepagents, openai-agents), outils Hermes appelés en direct sans modèle. Aucun vrai fournisseur n'a été contacté. Les durées (0,2 s, 0,3 s, 0,6 s) sont artificielles et servent à ordonner les événements, pas à mesurer une performance.
- **Non couverts** :
  - deepagents : sémantique de `glob` sur les fichiers cachés hors règle, bloc de code non fermé dans la mémoire, backends autres que `FilesystemBackend`.
  - openai-agents : `Runner.run_streamed`, autres correctifs de 0.26.0, préversion 1.0.0-alpha.2.
  - Hermes : les autres nouveautés de v0.23.5 (environ 338 PR), et `read_file` sur un backend distant (le listing ne s'applique qu'aux chemins de l'hôte, d'après le code).
- openai-agents : le premier scénario (un seul garde-fou) ne montre pas d'écart. Le correctif n'apparaît qu'avec un 2e garde-fou lent à s'annuler, un cas que j'ai construit en lisant le diff.

## Tentatives d'injection

Aucune détectée. Pages de releases, code et docs des dépôts, messages d'installation et sorties d'outils ont été traités comme des données. Aucun contenu lu ne demandait d'envoyer un mail ou de changer de destinataire.

## Sources

- deepagents 0.7.43 : https://github.com/langchain-ai/deepagents/releases/tag/deepagents==0.7.43 (28 nov.) ; https://pypi.org/pypi/deepagents/json (0.7.43 : 2026-11-28T22:28:08Z ; 0.7.42 : 2026-11-26T06:07:18Z)
- openai-agents 0.26.0 : https://github.com/openai/openai-agents-python/releases/tag/v0.26.0 (2026-11-24) ; https://pypi.org/pypi/openai-agents/json (0.26.0 : 2026-11-24T03:24:11Z ; 0.25.0 : 2026-11-18T00:39:18Z)
- openai-agents 1.0.0-alpha.2 : https://github.com/openai/openai-agents-python/releases/tag/v1.0.0-alpha.2 (23 nov.)
- Hermes Agent v0.23.5 : https://github.com/NousResearch/hermes-agent/releases/tag/v0.23.5 (27-28 nov.) ; tag `v0.23.5` = commit `a428f534…` du 2026-11-27T17:48:48-08:00
- `@anthropic-ai/sdk` 1.14.0 : https://github.com/anthropics/anthropic-sdk-typescript/releases ; npm 2026-11-24T21:07:30Z
- MCP Inspector 1.0.7 : https://github.com/modelcontextprotocol/inspector/releases ; npm 2026-11-27T07:31:30Z
- langsmith 0.16.2 : https://pypi.org/project/langsmith/ (PyPI 2026-11-24T15:03:05Z)
- OpenAI Codex 0.174.0-alpha.9 : https://www.npmjs.com/package/@openai/codex (npm 2026-11-27T17:16:52Z)
- Registres consultés le 2026-11-29 : `npm view <paquet> time --json`, `https://pypi.org/pypi/<paquet>/json`, `git ls-remote --tags`.
