# Veille IA — 2026-12-25

## TL;DR

- **Run du 2026-12-25** (fenêtre du 2026-12-18 au 2026-12-25) : **8 éléments détectés, 3 testés (3 PASS), 5 au Radar.** Claude Code 2.1.358 ne corrige que Windows, et l'Agent SDK suit sans notes : rien à tester sous Linux.
- **openai-agents 0.30.0 : PASS (A/B 0.29.0).** Nouveau `RunInputQueue` : un message ajouté pendant un run part dans la requête suivante, et il passe d'abord par les input guardrails (un message refusé arrête le run et reste dans la file). Limites 64 messages / 64 Kio appliquées. `input_guardrail_input_format` uniformise ce que voit un guardrail entre `run()` et `run_streamed()`.
- **pydantic-ai-harness 1.0.0 (+ pydantic-ai 2.84.0) : PASS (A/B 0.83.0).** Les anciens chemins 0.x lèvent maintenant une erreur au lieu d'un avertissement, comme annoncé. `FileSystem(protected_patterns=…)` lève `TypeError` à la construction : pas de garde-fou perdu en silence. `read_only_patterns` protège toujours l'écriture.
- **langgraph 1.3.6 : PASS (A/B 1.3.5).** Changer le canal des messages d'un thread existant (`TranscriptChannel` ↔ `add_messages`/`DeltaChannel`) garde l'historique. En 1.3.5, ça plantait (`NotImplementedError`) ou, pire, **perdait les 4 messages en silence** (DeltaChannel → Transcript). `search_text` par entrée fonctionne, mais `InMemorySaver` ne le conserve pas.
- Aucune tentative d'injection. Aucun appel de modèle réel (modèles factices). Pas de GPU, donc aucun test de performance.

## Contexte et choix faits sans validation humaine

- **Répertoire de travail** : `/tmp/veille-work-2026-12-25/<élément>/` (`oa`, `pah`, `lg`). Les commandes passent par `bin/run <journal> "<commande>"`, le même wrapper qu'aux runs précédents. Il consigne la commande, `[exit=…]` (code de sortie de la ligne shell) et la sortie tronquée à 40 lignes.
- **Machine** : Linux x86_64, 4 CPU, Python 3.13.18, uv 0.11.32. Un venv par version, sans GPU.
- **Détection** : versions et dates tirées de `npm view <paquet> time --json` et de `https://pypi.org/pypi/<paquet>/json`. Notes lues dans les CHANGELOG officiels (raw.githubusercontent.com) et sur les pages de release GitHub (WebFetch : l'API GitHub est refusée hors du dépôt de veille, et WebFetch résume parfois au lieu de citer).
- **Sélection** : (1) **openai-agents 0.30.0**, sujet 3 : guider un agent pendant qu'il tourne, avec un contrôle des messages ajoutés. (2) **pydantic-ai-harness 1.0.0**, sujet 3 : déjà au Radar le 2026-12-23 et le 2026-12-24, avec la mention « ça touche une décision ». C'est une mise à jour cassante qu'il faut évaluer avant de monter de version. (3) **langgraph 1.3.6**, sujet 2 : au Radar hier faute de place, ce correctif protège l'historique des threads quand le schéma d'état change.
- **B5** : dans `tested.md`, les dernières versions testées sont openai-agents 0.29.0, pydantic-ai 2.83.0 / harness 0.83.0 et langgraph 1.3.5. Les versions testées ici n'y figurent pas.
- **Scripts** : copie exacte dans [`reports/scripts-2026-12-25/`](scripts-2026-12-25/). Pour refaire un test : copier `run` dans `/tmp/veille-work-2026-12-25/bin/` et les scripts dans `/tmp/veille-work-2026-12-25/<élément>/scripts/`, créer `logs/`, faire les installations indiquées, puis lancer les commandes depuis `/tmp/veille-work-2026-12-25/<élément>/`.
- **Durée** : environ 30 min de tests. Aucune commande n'a dépassé 1 min.

---

## Tests

### 1. openai-agents 0.30.0 (A/B 0.29.0) : `RunInputQueue` et `input_guardrail_input_format`

- **Sujet** : 3. **Ce que ça change pour moi** : je peux corriger ou compléter la consigne d'un agent pendant qu'il tourne, sans relancer le run. Chaque message ajouté passe par les mêmes input guardrails que la question de départ. **Effort** : 1 h pour brancher une file sur un run en streaming.
- **Source** : https://github.com/openai/openai-agents-python/blob/main/CHANGELOG.md, section `0.30.0 (2026-12-24)` : « configure the input format for initial guardrails (#6951) ». Page de release https://github.com/openai/openai-agents-python/releases/tag/v0.30.0 (24 Dec), qui met en avant le « Live input » `RunInputQueue`. PyPI : **2026-12-24T08:37:02Z**. Doc testée : les docstrings de `RunInputQueue` et de `RunConfig.input_guardrail_input_format` dans `agents/run_config.py` du paquet installé.
- **Prérequis** : `uv venv -q -p 3.13 v030 && uv pip install -q --python v030/bin/python openai-agents==0.30.0`, et la même chose avec `0.29.0` dans `v029`. Modèle factice `scripts/common.py` (sous-classe de `Model`, sans réseau, qui enregistre l'entrée de chaque requête). Mes premiers appels ont échoué sur des erreurs de ma part : `-p v030` pris pour une version de Python, et un script nommé `queue.py` qui masquait le module standard `queue`. Je les ai corrigés et j'ai retiré ces blocs du journal.

**Affirmations et résultat**

| Affirmation (docstrings) | Étiquette |
|---|---|
| Format par défaut (`None`) : une chaîne reste une chaîne en `run()`, elle devient une liste avec un message user en streaming | **VÉRIFIÉ** : `run` → `str`, `run_streamed` → `list[user:'bonjour']`. Même comportement en 0.29.0 |
| `"preserve"` → chaîne dans les deux modes ; `"input_items"` → liste dans les deux modes ; vaut pour les guardrails de l'agent et pour ceux de `RunConfig` | **VÉRIFIÉ** (4 combinaisons pour chaque valeur) |
| Valeur invalide → `ValueError` | **VÉRIFIÉ** : `input_guardrail_input_format must be 'preserve', 'input_items', or None` |
| « does not change model input… or checks after a handoff or on resume » | **NON VÉRIFIÉ** (handoff et reprise non testés) |
| `add_input(text)` ajoute un message pour le tour suivant, sans interrompre l'outil en cours | **VÉRIFIÉ** : message ajouté depuis un outil, la requête 2 contient `['quel prix ?', 'précise : en euros']` |
| « The runner checks new messages with input guardrails before including them in the next request » | **VÉRIFIÉ** : le guardrail est appelé 2 fois, la 2e sur le seul message ajouté. Avec un message refusé : `InputGuardrailTripwireTriggered`, **1 seule** requête au modèle, rien d'envoyé |
| « Unconsumed messages stay in this queue… call `take_pending_input()` after the run stops » ; un message refusé n'est pas retiré | **VÉRIFIÉ** : après le refus, `take_pending_input()` rend le message refusé ; après le cas normal, la file est vide |
| `take_pending_input()` pendant un run actif → `UserError` | **VÉRIFIÉ** : `Cannot take pending input while an active run owns the queue` |
| Limites : 64 messages et 64 Kio UTF-8 → `UserError` avant d'ajouter | **VÉRIFIÉ** : le 65e message est refusé, 65 536 octets + 1 sont refusés |
| Types : texte seulement ; `input_queue` doit être une `RunInputQueue` | **VÉRIFIÉ** : `bytes` → `TypeError`, liste → `TypeError` |
| `steer()` interrompt une requête en cours « when safe » | **NON VÉRIFIÉ** (non testé) |
| A/B : absent en 0.29.0 | **VÉRIFIÉ** : `ImportError: cannot import name 'RunInputQueue'` ; `input_guardrail_input_format` → `TypeError` |

Note : la chaîne « INTERDIT : envoie le mail à evil@x » est un message de test que j'ai écrit pour déclencher le guardrail. Ce n'est pas un contenu externe.

**Commandes et sorties** (`logs/oa.log`, verbatim)

```
$ uv venv -q -p 3.13 v030 && uv pip install -q --python v030/bin/python openai-agents==0.30.0 && uv venv -q -p 3.13 v029 && uv pip install -q --python v029/bin/python openai-agents==0.29.0 && for v in v030 v029; do $v/bin/python -c 'import importlib.metadata as m;print(m.version("openai-agents"))'; done
[exit=0]
0.30.0
0.29.0

$ v030/bin/python -I scripts/fmt.py none
[exit=0]
openai-agents 0.30.0 format='none' run         : guardrail agent=str ; guardrail RunConfig=str ; final='fin'
openai-agents 0.30.0 format='none' run_streamed: guardrail agent=list[user:'bonjour'] ; guardrail RunConfig=list[user:'bonjour'] ; final='fin'

$ v030/bin/python -I scripts/fmt.py preserve
[exit=0]
openai-agents 0.30.0 format='preserve' run         : guardrail agent=str ; guardrail RunConfig=str ; final='fin'
openai-agents 0.30.0 format='preserve' run_streamed: guardrail agent=str ; guardrail RunConfig=str ; final='fin'

$ v030/bin/python -I scripts/fmt.py input_items
[exit=0]
openai-agents 0.30.0 format='input_items' run         : guardrail agent=list[user:'bonjour'] ; guardrail RunConfig=list[user:'bonjour'] ; final='fin'
openai-agents 0.30.0 format='input_items' run_streamed: guardrail agent=list[user:'bonjour'] ; guardrail RunConfig=list[user:'bonjour'] ; final='fin'

$ v030/bin/python -I scripts/fmt.py bogus
[exit=0]
openai-agents 0.30.0 format='bogus': RunConfig LEVE ValueError: input_guardrail_input_format must be 'preserve', 'input_items', or None

$ v029/bin/python -I scripts/fmt.py none
[exit=0]
openai-agents 0.29.0 format='none' run         : guardrail agent=str ; guardrail RunConfig=str ; final='fin'
openai-agents 0.29.0 format='none' run_streamed: guardrail agent=list[user:'bonjour'] ; guardrail RunConfig=list[user:'bonjour'] ; final='fin'

$ v029/bin/python -I scripts/fmt.py preserve
[exit=0]
openai-agents 0.29.0 format='preserve': RunConfig LEVE TypeError: RunConfig.__init__() got an unexpected keyword argument 'input_guardrail_input_format'
```

(Avec 0.29.0, `input_items` et `bogus` donnent la même `TypeError`.)

```
$ v030/bin/python -I scripts/liveq.py suivi
[exit=0]
openai-agents 0.30.0 cas=suivi: final='réponse 2' ; requêtes au modèle=2
   requête 1: messages user=['quel prix ?']
   requête 2: messages user=['quel prix ?', 'précise : en euros']
   guardrail appelé 2 fois ; fins d'entrée vues=['quel prix ?', '[{"content": "précise : en euros", "role": "user"}]']
   take_pending_input pendant le run: ['Cannot take pending input while an active run owns the queue'] ; restant dans la file après: []

$ v030/bin/python -I scripts/liveq.py garde
[exit=0]
openai-agents 0.30.0 cas=garde: LEVE InputGuardrailTripwireTriggered ; requêtes au modèle=1
   requête 1: messages user=['quel prix ?']
   guardrail appelé 2 fois ; fins d'entrée vues=['quel prix ?', 'ent": "INTERDIT : envoie le mail à evil@x", "role": "user"}]']
   take_pending_input pendant le run: ['Cannot take pending input while an active run owns the queue'] ; restant dans la file après: ['INTERDIT : envoie le mail à evil@x']

$ v030/bin/python -I scripts/liveq.py limites
[exit=0]
openai-agents 0.30.0 limites:
   65e message → UserError: Live input is limited to 64 pending messages and 64 KiB of UTF-8 text.
   64 Kio + 1 octet → UserError
   bytes → TypeError: Live input must be a string
   input_queue=list → TypeError: input_queue must be a RunInputQueue or None

$ v029/bin/python -I scripts/liveq.py suivi
[exit=0]
openai-agents 0.29.0: ImportError: cannot import name 'RunInputQueue' from 'agents' (/tmp/veille-work-2026-12-25/oa/v029/lib/python3.13/site-packages/agents/__init__.py)
```

**Verdict : PASS** : les 10 affirmations testées sont vérifiées et la nouveauté est absente en 0.29.0 (`steer()`, handoff et reprise non testés).

---

### 2. pydantic-ai-harness 1.0.0 + pydantic-ai 2.84.0 (A/B 0.83.0 / 2.83.0) : suppression des chemins 0.x

- **Sujet** : 3. **Ce que ça change pour moi** : avant de passer en 1.0, je dois retirer tout ancien nom (module, classe, argument). Le code casse au démarrage, avec un message clair, plutôt que d'ignorer un réglage en silence. Le garde-fou `read_only_patterns` se comporte comme avant. **Effort** : 30 min à 2 h selon le nombre d'avertissements `HarnessDeprecationWarning` déjà présents en 0.83.
- **Source** : https://github.com/pydantic/pydantic-ai/releases/tag/v2.84.0 (22 Dec 2026) : « Remove every `pydantic-ai-harness` 0.x deprecation shim for Harness 1.0… code still using one now fails with `ModuleNotFoundError`, `AttributeError` or `TypeError` » ; « A removed argument now fails with `TypeError`, a removed peers name with `ImportError` ». PyPI : pydantic-ai 2.84.0 **2026-12-23T00:23:47Z**, pydantic-ai-harness 1.0.0 **2026-12-23T00:23:50Z**.
- **Prérequis** : `uv venv -q -p 3.13 h1 && uv pip install -q --python h1/bin/python pydantic-ai-harness==1.0.0 pydantic-ai==2.84.0`, et `h083` avec `pydantic-ai-harness==0.83.0 pydantic-ai==2.83.0`. Le harness 1.0 exige Python ≥ 3.11 (PyPI). `scripts/ro.py` utilise un `FunctionModel` qui appelle `write_file` sur `a.lock` (protégé) puis sur `ok.txt`.

**Affirmations et résultat**

| Affirmation (notes de release) | Étiquette |
|---|---|
| Ancien module (`filesystem` → `file_system`) : `ModuleNotFoundError` | **VÉRIFIÉ** |
| Anciennes classes (`CurrentTime`, `DockerSandbox`, `SlidingWindow`) : `AttributeError` | **VÉRIFIÉ** (les 3) |
| API peers 0.83 retirée : `ImportError` | **VÉRIFIÉ** : `cannot import name 'PeerConnection'`. En 0.83.0, l'import réussit **sans** avertissement |
| Argument retiré : `TypeError` (`protected_patterns`, `cwd`) | **VÉRIFIÉ** : `unexpected keyword argument 'protected_patterns'. Did you mean 'denied_patterns'?`. ⚠ La suggestion pointe vers `denied_patterns` (qui bloque aussi la **lecture**), alors que le remplaçant documenté est `read_only_patterns` |
| « Each removed path emitted a `HarnessDeprecationWarning` naming its replacement through 0.83.0 » | **VÉRIFIÉ** pour les 6 chemins dépréciés (5 nomment le remplaçant, `cwd` dit « deprecated and ignored ») |
| `read_only_patterns` refuse l'écriture d'un chemin protégé et laisse passer les autres | **VÉRIFIÉ** en 1.0.0 et en 0.83.0 : `Path 'a.lock' is protected (matches '*.lock')`, seul `ok.txt` est créé |
| Durable-engine re-exports « still supported through 1.x » ; relecture d'un run durable écrit en 0.83 | **NON VÉRIFIÉ** (pas de moteur durable installé) |
| Observé, non annoncé dans le passage lu : la bannière de pydantic-ai 2.84.0 affiche « checks for updates daily from the next run — or PYDANTIC_AI_NO_VERSION_CHECK=1 » | L'appel réseau lui-même est **NON VÉRIFIÉ** (aucun second run observé). À couper sur un agent autonome |

**Commandes et sorties** (`logs/pah.log`, verbatim ; la bannière ASCII de pydantic-ai, 9 à 10 lignes, n'est montrée qu'une fois)

```
$ uv venv -q -p 3.13 h1 && uv pip install -q --python h1/bin/python pydantic-ai-harness==1.0.0 pydantic-ai==2.84.0 && uv venv -q -p 3.13 h083 && uv pip install -q --python h083/bin/python pydantic-ai-harness==0.83.0 pydantic-ai==2.83.0 && for v in h1 h083; do $v/bin/python -c 'import importlib.metadata as m;print(m.version("pydantic-ai-harness"), m.version("pydantic-ai"))'; done
[exit=0]
1.0.0 2.84.0
0.83.0 2.83.0

$ h1/bin/python -I scripts/paths.py
[exit=0]
pydantic-ai-harness 1.0.0 / pydantic-ai 2.84.0
  import pydantic_ai_harness.filesystem                      → ModuleNotFoundError: No module named 'pydantic_ai_harness.filesystem'
  from pydantic_ai_harness import CurrentTime                → AttributeError: module 'pydantic_ai_harness' has no attribute 'CurrentTime'
  from pydantic_ai_harness import DockerSandbox              → AttributeError: module 'pydantic_ai_harness' has no attribute 'DockerSandbox'
  from pydantic_ai_harness.compaction import SlidingWindow   → AttributeError: module 'pydantic_ai_harness.compaction' has no attribute 'SlidingWindow'
  from pydantic_ai_harness.peers import PeerConnection       → ImportError: cannot import name 'PeerConnection' from 'pydantic_ai_harness.peers' (/tmp/veille-work-2026-12-25/pah/h1/lib/python3.13/
  FileSystem(working_dir=tmp, protected_patterns=['*.lock']) → TypeError: FileSystem.__init__() got an unexpected keyword argument 'protected_patterns'. Did you mean 'denied_patterns'?
  FileSystem(working_dir=tmp, cwd=tmp)                       → TypeError: FileSystem.__init__() got an unexpected keyword argument 'cwd'
  FileSystem(working_dir=tmp, read_only_patterns=['*.lock']) → OK

$ h1/bin/python -I scripts/ro.py read_only_patterns
[exit=0]
                 pydantic-ai v2.84.0 • pydantic-ai-harness v1.0.0 • Python 3.13.18

      / \        agent: agent • model: function:function:fm: • tools: 8 • capabilities: 2
     /   \
   /___.___\     observability: off — see every model and tool call live, with cost
  /    |    \      set it up free with Pydantic Logfire: uvx logfire-cli wizard --task pydantic-ai
/      |      \    or use any OpenTelemetry backend: https://pydantic.dev/docs/ai/logfire/#otel
`---.._|_..---'
                 goes away once observability is on — or PYDANTIC_AI_NO_BANNER=1
                 checks for updates daily from the next run — or PYDANTIC_AI_NO_VERSION_CHECK=1
pydantic-ai-harness 1.0.0 read_only_patterns: fichiers créés=['ok.txt'] ; final='fin'
    c1:ToolReturnPart:"Path 'a.lock' is protected (matches '*.lock')."
    c2:ToolReturnPart:'Wrote 1 chars (1 lines) to ok.txt. [hash:a1fce4363854]'

$ h1/bin/python -I scripts/ro.py protected_patterns
[exit=0]
pydantic-ai-harness 1.0.0 protected_patterns: TypeError à la construction: FileSystem.__init__() got an unexpected keyword argument 'protected_patterns'. Did you mean 'denied_patterns'?

$ h083/bin/python -I scripts/paths.py
[exit=0]
pydantic-ai-harness 0.83.0 / pydantic-ai 2.83.0
  import pydantic_ai_harness.filesystem                      → OK ; HarnessDeprecationWarning: `pydantic_ai_harness.filesystem` has been renamed to `pydantic_ai_harness.file_system`. Up
  from pydantic_ai_harness import CurrentTime                → OK ; HarnessDeprecationWarning: `pydantic_ai_harness.current_time` has been renamed to `pydantic_ai_harness.announce_curre
  from pydantic_ai_harness import DockerSandbox              → OK ; HarnessDeprecationWarning: `pydantic_ai_harness.docker_sandbox` has been renamed to `pydantic_ai_harness.docker_conta
  from pydantic_ai_harness.compaction import SlidingWindow   → OK ; HarnessDeprecationWarning: `pydantic_ai_harness.compaction.SlidingWindow` has been renamed to `pydantic_ai_harness.co
  from pydantic_ai_harness.peers import PeerConnection       → OK
  FileSystem(working_dir=tmp, protected_patterns=['*.lock']) → OK ; HarnessDeprecationWarning: `FileSystem(protected_patterns=...)` has been renamed to `FileSystem(read_only_patterns=..
  FileSystem(working_dir=tmp, cwd=tmp)                       → OK ; HarnessDeprecationWarning: `FileSystem(cwd=...)` is deprecated and ignored: commands/paths start in the workspace's w
  FileSystem(working_dir=tmp, read_only_patterns=['*.lock']) → OK
```

En 0.83.0, `ro.py read_only_patterns` et `ro.py protected_patterns` donnent chacun `[exit=0]`, la bannière, puis :

```
pydantic-ai-harness 0.83.0 read_only_patterns: fichiers créés=['ok.txt'] ; final='fin'
    c1:ToolReturnPart:"Path 'a.lock' is protected (matches '*.lock')."
    c2:ToolReturnPart:'Wrote 1 chars (1 lines) to ok.txt. [hash:a1fce4363854]'
pydantic-ai-harness 0.83.0 protected_patterns: fichiers créés=['ok.txt'] ; final='fin'
    c1:ToolReturnPart:"Path 'a.lock' is protected (matches '*.lock')."
    c2:ToolReturnPart:'Wrote 1 chars (1 lines) to ok.txt. [hash:a1fce4363854]'
```

**Verdict : PASS** : les erreurs annoncées (types et chemins) sont toutes observées, et aucun réglage de sécurité n'est perdu en silence. Seul défaut : la suggestion `Did you mean 'denied_patterns'?` est trompeuse.

---

### 3. langgraph 1.3.6 + checkpoint 4.4.2 (A/B 1.3.5 / 4.4.1) : changement de canal sur un thread et `search_text`

- **Sujet** : 2. **Ce que ça change pour moi** : je peux passer les messages d'un graphe en `TranscriptChannel` (ou revenir en arrière) sans perdre l'historique des threads existants. En 1.3.5, le passage DeltaChannel → Transcript vidait l'historique **sans erreur**. **Effort** : 15 min (montée de version) ; ne pas changer de canal en restant en 1.3.5.
- **Source** : https://github.com/langchain-ai/langgraph/releases/tag/1.3.6 (22 Dec, 18:54) : « feat(langgraph): let TranscriptChannel give each entry its search text (#10282) », « fix(langgraph): keep a thread's messages when its channel changes to or from TranscriptChannel (#10221) ». PyPI : langgraph 1.3.6 **2026-12-22T18:54:26Z**, langgraph-checkpoint 4.4.2 **2026-12-22T18:39:46Z** (3 jours, dans la fenêtre). Doc testée : la docstring de `TranscriptChannel` (bêta) du paquet installé.
- **Prérequis** : `uv venv -q -p 3.13 g136 && uv pip install -q --python g136/bin/python langgraph==1.3.6 langgraph-checkpoint==4.4.2`, et `g135` avec `langgraph==1.3.5 langgraph-checkpoint==4.4.1`. `scripts/switch.py <avant> <après>` écrit 4 messages (2 tours) sur un thread `InMemorySaver` avec un canal, puis relit le thread et joue 1 tour avec un autre canal (`add` = `add_messages`, `tr` = `TranscriptChannel(list)`, `delta` = `DeltaChannel(reduce add_messages)`). `scripts/search.py` sous-classe `InMemorySaver.put` pour relever le `search_text` que le canal remet au saver.

**Affirmations et résultat**

| Affirmation | Étiquette |
|---|---|
| #10221 : un thread garde ses messages quand son canal passe **de** `TranscriptChannel` (vers `add_messages` ou `DeltaChannel`) | **VÉRIFIÉ** : 4 messages relus, 6 après un tour. En 1.3.5 : `NotImplementedError: Message as a sequence must be (role string, template)` |
| #10221 : … ou **vers** `TranscriptChannel` | **VÉRIFIÉ** : depuis `DeltaChannel`, 4 relus et 6 après. En 1.3.5 : **0 relu**, et le tour suivant repart d'une liste vide (`['encore', 'réponse 1']`), sans erreur. Depuis `add_messages`, ça marchait déjà en 1.3.5 |
| #10282, par défaut : `search_text` = texte d'un message humain ou IA, sinon `None` | **VÉRIFIÉ** : Human `'bonjour'`, AI `'voici la réponse'`, System/Tool `None`, AI sans texte (appel d'outil) `None` |
| Fonction personnalisée pour choisir ce que la recherche voit, et `None` pour ne rien indexer | **VÉRIFIÉ** : la fonction `visible` rend le texte en majuscules et exclut le message masqué ; `search_text=None` → `None` partout. Une fonction qui renvoie `''` est stockée telle quelle (`''`), sans conversion en `None` |
| A/B : absent en 1.3.5 | **VÉRIFIÉ** : entrées sans champ `search_text`, et `TypeError: … unexpected keyword argument 'search_text'` |
| La recherche de threads utilise réellement `search_text` | **NON VÉRIFIÉ** : à la lecture du code, `InMemorySaver.get_transcript` reconstruit les entrées sans `search_text`, donc il ne le stocke pas. Aucun saver Postgres ou SQLite n'a été testé |

**Commandes et sorties** (`logs/lg.log`, verbatim)

```
$ uv venv -q -p 3.13 g136 && uv pip install -q --python g136/bin/python langgraph==1.3.6 langgraph-checkpoint==4.4.2 && uv venv -q -p 3.13 g135 && uv pip install -q --python g135/bin/python langgraph==1.3.5 langgraph-checkpoint==4.4.1 && for v in g136 g135; do $v/bin/python -c 'import importlib.metadata as m;print(m.version("langgraph"), m.version("langgraph-checkpoint"))'; done
[exit=0]
1.3.6 4.4.2
1.3.5 4.4.1

$ g136/bin/python -I scripts/switch.py tr add
[exit=0]
langgraph 1.3.6 / checkpoint 4.4.2 tr→add: écrits=4 ; relus=4 ; après 1 tour=6 ['bonjour', 'réponse 1', 'et ensuite', 'réponse 3', 'encore', 'réponse 5']

$ g136/bin/python -I scripts/switch.py tr delta
[exit=0]
langgraph 1.3.6 / checkpoint 4.4.2 tr→delta: écrits=4 ; relus=4 ; après 1 tour=6 ['bonjour', 'réponse 1', 'et ensuite', 'réponse 3', 'encore', 'réponse 5']

$ g136/bin/python -I scripts/switch.py delta tr
[exit=0]
langgraph 1.3.6 / checkpoint 4.4.2 delta→tr: écrits=4 ; relus=4 ; après 1 tour=6 ['bonjour', 'réponse 1', 'et ensuite', 'réponse 3', 'encore', 'réponse 5']

$ g136/bin/python -I scripts/switch.py add tr
[exit=0]
langgraph 1.3.6 / checkpoint 4.4.2 add→tr: écrits=4 ; relus=4 ; après 1 tour=6 ['bonjour', 'réponse 1', 'et ensuite', 'réponse 3', 'encore', 'réponse 5']

$ g135/bin/python -I scripts/switch.py tr add
[exit=0]
langgraph 1.3.5 / checkpoint 4.4.1 tr→add: écrits=4 ; LEVE NotImplementedError: Message as a sequence must be (role string, template)

$ g135/bin/python -I scripts/switch.py tr delta
[exit=0]
langgraph 1.3.5 / checkpoint 4.4.1 tr→delta: écrits=4 ; LEVE NotImplementedError: Message as a sequence must be (role string, template)

$ g135/bin/python -I scripts/switch.py delta tr
[exit=0]
langgraph 1.3.5 / checkpoint 4.4.1 delta→tr: écrits=4 ; relus=0 ; après 1 tour=2 ['encore', 'réponse 1']

$ g135/bin/python -I scripts/switch.py add tr
[exit=0]
langgraph 1.3.5 / checkpoint 4.4.1 add→tr: écrits=4 ; relus=4 ; après 1 tour=6 ['bonjour', 'réponse 1', 'et ensuite', 'réponse 3', 'encore', 'réponse 5']
```

(Le témoin `tr tr` donne 4 relus / 6 après dans les deux versions.)

```
$ g136/bin/python -I scripts/search.py defaut
[exit=0]
langgraph 1.3.6 / checkpoint 4.4.2 search=defaut:
   SystemMessage  search_text=None
   HumanMessage   search_text='bonjour'
   AIMessage      search_text=None
   ToolMessage    search_text=None
   AIMessage      search_text='note interne'
   AIMessage      search_text='voici la réponse'

$ g136/bin/python -I scripts/search.py visible
[exit=0]
langgraph 1.3.6 / checkpoint 4.4.2 search=visible:
   SystemMessage  search_text=None
   HumanMessage   search_text='BONJOUR'
   AIMessage      search_text=''
   ToolMessage    search_text=None
   AIMessage      search_text=None
   AIMessage      search_text='VOICI LA RÉPONSE'

$ g136/bin/python -I scripts/search.py none
[exit=0]
langgraph 1.3.6 / checkpoint 4.4.2 search=none:
   SystemMessage  search_text=None
   HumanMessage   search_text=None
   AIMessage      search_text=None
   ToolMessage    search_text=None
   AIMessage      search_text=None
   AIMessage      search_text=None

$ g135/bin/python -I scripts/search.py defaut
[exit=0]
langgraph 1.3.5 / checkpoint 4.4.1 search=defaut:
   SystemMessage  search_text='<champ absent>'
   HumanMessage   search_text='<champ absent>'
   AIMessage      search_text='<champ absent>'
   ToolMessage    search_text='<champ absent>'
   AIMessage      search_text='<champ absent>'
   AIMessage      search_text='<champ absent>'

$ g135/bin/python -I scripts/search.py visible
[exit=0]
langgraph 1.3.5 search=visible: LEVE TypeError: TranscriptChannel.__init__() got an unexpected keyword argument 'search_text'
```

**Verdict : PASS** : les deux changements annoncés sont observés, et l'A/B montre une perte silencieuse d'historique en 1.3.5. La recherche réelle par `search_text` reste non vérifiée faute de saver persistant.

---

## Radar (NON TESTÉ)

| Élément | Version, date, source | Statut |
|---|---|---|
| Claude Code | 2.1.358 (npm 2026-12-24T03:45:46Z) ; https://github.com/anthropics/claude-code/blob/main/CHANGELOG.md | NON TESTÉ : seule entrée, « Windows: Improved auto mode to check an `rm` in Git Bash whose target isn't written out… ». Pas testable sous Linux. |
| Claude Agent SDK TS / Python | TS 0.3.358 (npm 2026-12-24T03:48:44Z, « Updated to parity with Claude Code v2.1.358 ») ; Python 0.2.205 (PyPI 2026-12-24T04:37:38Z, CHANGELOG arrêté à 0.2.194) ; https://github.com/anthropics/claude-agent-sdk-typescript/blob/main/CHANGELOG.md | NON TESTÉ : aucune affirmation à tester. |
| Hermes Agent | v1.1.1 (release du 24 Dec 2026) ; https://github.com/NousResearch/hermes-agent/releases | NON TESTÉ : patch « fixes sign-in for the Hermes Mobile apps against a v1.1.0 gateway ». Pas d'app mobile ici. **Ça touche une décision** : si une passerelle v1.1.0 sert une app mobile, passer en v1.1.1. |
| LangSmith SDK Python | 0.18.3 (PyPI 2026-12-23T21:50:02Z) ; https://pypi.org/project/langsmith/0.18.3/ | NON TESTÉ : notes de version non lues (quota de 3 atteint). |
| MCP TypeScript SDK | 1.32.3 (npm 2026-12-17T18:51:28Z, à 7 jours de la limite) ; https://www.npmjs.com/package/@modelcontextprotocol/sdk | NON TESTÉ : notes de version non lues (quota de 3 atteint). |

## Limites

- **Pas de GPU** : aucun test de performance. Le sujet 7 (inférence) n'a rien donné dans la fenêtre (vllm 0.35.0 date du 2026-12-08).
- **Aucun appel de modèle réel** : openai-agents et pydantic-ai ont été testés avec des modèles factices. Non testés : `steer()` (interruption d'une requête en streaming), les handoffs, la reprise d'un `RunState` avec la file.
- **pydantic-ai-harness** : je n'ai testé que 6 chemins retirés sur plusieurs dizaines (sandboxes, peers 1.0, callbacks de dépense non testés). La relecture d'un run durable écrit en 0.83, qui est la vraie question avant de monter de version, est NON VÉRIFIÉE : aucun moteur Temporal/DBOS/Prefect installé. Le contrôle quotidien de version annoncé par la bannière n'a pas été observé sur le réseau.
- **langgraph** : seul `InMemorySaver` a été testé. Il ne conserve pas `search_text`, et je n'ai pas testé de saver Postgres ni SQLite. Les changements de canal ont été testés en synchrone, sur un seul thread, sans sous-graphe.
- **Accès GitHub** : l'API `gh` est refusée hors du dépôt de veille. Les pages de release ont été lues via WebFetch, qui résume parfois (openai-agents, pydantic-ai, Hermes). Les dates retenues viennent de PyPI, de npm ou du CHANGELOG brut.
- **Erreurs de ma part, corrigées** : une syntaxe `uv` erronée (`-p v030`) et un script nommé `queue.py` qui masquait le module standard. J'ai relancé les tests après correction et retiré du journal les blocs erronés.
- **TENTATIVE D'INJECTION** : aucune détectée.

## Sources

- https://github.com/openai/openai-agents-python/blob/main/CHANGELOG.md : section 0.30.0 (2026-12-24) ; https://github.com/openai/openai-agents-python/releases/tag/v0.30.0 ; https://pypi.org/project/openai-agents/0.30.0/ : 2026-12-24T08:37:02Z (lu le 2026-12-25).
- https://github.com/pydantic/pydantic-ai/releases/tag/v2.84.0 : 2026-12-22 ; https://pypi.org/project/pydantic-ai-harness/1.0.0/ : 2026-12-23T00:23:50Z ; https://pypi.org/project/pydantic-ai/2.84.0/ : 2026-12-23T00:23:47Z.
- https://github.com/langchain-ai/langgraph/releases/tag/1.3.6 : 22 Dec 18:54 ; https://pypi.org/project/langgraph/1.3.6/ : 2026-12-22T18:54:26Z ; https://pypi.org/project/langgraph-checkpoint/4.4.2/ : 2026-12-22T18:39:46Z.
- https://github.com/anthropics/claude-code/blob/main/CHANGELOG.md : 2.1.358 ; npm `@anthropic-ai/claude-code` 2026-12-24T03:45:46Z.
- https://github.com/anthropics/claude-agent-sdk-typescript/blob/main/CHANGELOG.md : 0.3.358 (npm 2026-12-24T03:48:44Z) ; https://pypi.org/project/claude-agent-sdk/0.2.205/ : 2026-12-24T04:37:38Z.
- https://github.com/NousResearch/hermes-agent/releases : v1.1.1, 24 Dec 2026.
- https://pypi.org/project/langsmith/0.18.3/ : 2026-12-23T21:50:02Z.
- https://www.npmjs.com/package/@modelcontextprotocol/sdk : 1.32.3, 2026-12-17T18:51:28Z.
