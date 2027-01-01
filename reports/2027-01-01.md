# Veille IA — 2027-01-01

## TL;DR

- **Run du 2027-01-01** (fenêtre du 2026-12-25 au 2027-01-01) : **8 éléments détectés, 2 testés (2 PASS), 6 au Radar.** Rien de nouveau côté Claude Code et Agent SDK depuis 2.1.358 / 0.3.358 (24 déc.).
- **agno 3.3.7 : PASS (A/B 3.3.6).** En 3.3.6, un client pouvait renvoyer `confirmed=True` sur un appel d'outil dont un admin avait **rejeté** l'approbation, et l'outil s'exécutait. C'est refusé en 3.3.7 dans les 3 chemins testés. Nouveau `FallbackConfig(sticky=True, retry_primary_after=…)` conforme à la doc.
- **strands-agents 1.72.0 : PASS (A/B 1.71.0).** En 1.71.0, le contexte de passation d'un Swarm **fuyait dans les appels suivants** et grossissait à chaque appel. C'est corrigé en 1.72.0. Nouvelle option `namespace` de `CedarAuthorization` conforme.
- Pas de 3ᵉ test : aucun autre candidat n'avait d'affirmation ciblée testable ici (voir Radar).
- Aucune tentative d'injection. Aucun appel de modèle réel : modèles factices et faux serveurs locaux. Pas de GPU, donc aucun test de performance.

## Contexte et choix faits sans validation humaine

- **Répertoire de travail** : `/tmp/veille-work-2027-01-01/<élément>/` (`agno`, `strands`). Les commandes passent par `bin/run <journal> "<commande>"`, le même wrapper qu'aux runs précédents. Il consigne la commande, `[exit=…]` et la sortie tronquée à 40 lignes. `[exit=…]` est le code de **la dernière commande** de la ligne (le `grep -v` qui retire les lignes vides) : les erreurs Python apparaissent donc dans la sortie, pas dans le code.
- **Machine** : Linux x86_64, Python 3.13.18, uv 0.11.32 (un venv `uv venv -p 3.13` par version), sans GPU.
- **Détection** : versions et dates tirées de `https://pypi.org/pypi/<paquet>/json` (date du premier fichier publié) et de `npm view <paquet> time --json`. Notes de version lues sur les pages GitHub Releases via WebFetch, qui résume au lieu de citer mot pour mot. L'API GitHub n'est pas ouverte à ce run pour ces dépôts (403). J'ai donc lu le **diff du code installé** entre les deux versions pour viser les tests.
- **Sélection** : (1) **agno 3.3.7**, sujet 3 (permissions, reprise sur erreur) : un correctif d'approbation et un mode de repli. (2) **strands-agents 1.72.0**, sujet 3 (harnais multi-agents, autorisation Cedar). J'ai **choisi de ne tester que 2 éléments**. Les autres candidats sont soit côté plateforme (langsmith), soit surtout de l'interface (Hermes), soit sans GPU (vllm), soit sans notes lues.
- **B5** : `tested.md` ne contient ni agno ni strands-agents.
- **Scripts** : copie exacte dans [`reports/scripts-2027-01-01/`](scripts-2027-01-01/) (`run`, `agno/appr.py`, `agno/sticky.py`, `strands/swarm.py`, `strands/cedar.py`). Pour refaire un test : copier `run` dans `/tmp/veille-work-2027-01-01/bin/` et le script dans `/tmp/veille-work-2027-01-01/<élément>/scripts/`, créer `logs/`, faire les installations indiquées, puis lancer les commandes depuis `/tmp/veille-work-2027-01-01/<élément>/`.
- **Identifiants** : les seules clés passées aux outils sont des chaînes factices (`FAKE`, `FAKE-KEY`). Les scripts agno **retirent** les variables `OPENAI_*` / `AGNO_*` héritées sans les lire.
- **Durée** : environ 30 min de tests, aucun test arrêté par le délai.

---

## Tests

### 1. agno 3.3.7 (A/B 3.3.6) : approbation rejetée contre `confirmed=True` du client, repli « sticky »

- **Sujet** : 3 (permissions, reprise sur erreur). **Ce que ça change pour moi** : avec un `@approval` agno, un refus d'admin n'était qu'indicatif si le client renvoyait ses propres `requirements` ou son objet run. En 3.3.7 le refus l'emporte toujours, et `sticky=True` évite de retaper un modèle primaire en panne à chaque run. **Effort** : 15 min (`pip install agno==3.3.7`, puis ajouter `sticky=True, retry_primary_after=300` aux `FallbackConfig`).
- **Source** : https://github.com/agno-agi/agno/releases/tag/v3.3.7 (publiée le 31 déc. à 03:15). Bug Fixes : « A rejected approval now stops the tool on every continue path » ; « a client's `confirmed=True` or filled-in input cannot override it ». New Features : « With `FallbackConfig(sticky=True)`, later runs keep using the fallback that took over » ; « `retry_primary_after` sets when to try the primary again ». PyPI : 3.3.7 **2026-12-31T03:16:20Z**, 3.3.6 2026-12-23T19:43:48Z.
- **Prérequis** : `uv venv -p 3.13 v336 && uv venv -p 3.13 v337`, puis `agno==3.3.6` / `==3.3.7` + `openai` (3.77.0 résolu) + `sqlalchemy==2.0.45` (pour `SqliteDb`).
- **Méthode** : `scripts/appr.py <cas>` démarre un faux serveur OpenAI local. Son 1er appel renvoie un tool_call `drop_table(name="clients")`, les suivants du texte. L'outil porte `@approval` et crée un fichier témoin `DROPPED` s'il s'exécute. Le run se met en pause. L'approbation est passée à `rejected` en base (`db.update_approval(..., status="rejected")`). Puis le client reprend le run de 4 façons : `req` (`continue_run(run_id=…, requirements=…)` après `r.confirm()`), `runobj` (`continue_run(run_response=run)` avec `confirmed=True`), `strip` (idem, et le client efface aussi `approval_type` / `approval_id`), `runid` (sans décision client). Témoin : approbation `approved` + `req`. `scripts/sticky.py <cas>` : le primaire répond toujours 500, le secours « ok ». On compte les requêtes reçues par chacun sur 3 runs.

**Affirmations et résultat**

| Affirmation (release v3.3.7) | Étiquette |
|---|---|
| Une approbation rejetée arrête l'outil sur tous les chemins de reprise ; le `confirmed=True` du client ne peut pas la contourner | **VÉRIFIÉ** pour 3 chemins (`requirements`, objet run, objet run sans marqueur d'approbation) : en 3.3.6 l'outil s'exécute (`outil exécuté: True`, `table clients supprimée`), en 3.3.7 il ne s'exécute pas (`False`). Sans décision client, refus dans les deux versions. Une approbation `approved` exécute toujours l'outil |
| (même entrée) une saisie utilisateur (« filled-in input ») ne peut pas non plus contourner le refus | **NON VÉRIFIÉ** : seul `requires_confirmation` a été testé, pas `requires_user_input` ni `external_execution` |
| `sticky=True` : les runs suivants restent sur le repli qui a pris le relais | **VÉRIFIÉ** : primaire appelé 1 fois sur 3 runs (3 fois sur 3 sans `sticky`) |
| `retry_primary_after` fixe quand réessayer le primaire | **VÉRIFIÉ** : avec 1,0 s, le 4ᵉ run lancé après 1,2 s réessaie le primaire (compteur 1 → 2). Une valeur négative lève `ValueError` dès la construction |
| Absent de 3.3.6 | **VÉRIFIÉ** : `TypeError … unexpected keyword argument 'sticky'` |
| Ingestion de sites web, progression des outils, statut des tâches MCP, RBAC `HEAD`, autres correctifs | **NON VÉRIFIÉ** (non testé) |

**Commandes et sorties** (`logs/install.log`, `logs/appr.log`, `logs/sticky.log`, verbatim, extraits)

```
$ uv venv -q -p 3.13 v336 && uv venv -q -p 3.13 v337 && uv pip install -q --python v336/bin/python agno==3.3.6 openai && uv pip install -q --python v337/bin/python agno==3.3.7 openai && for v in v336 v337; do $v/bin/python -c 'import importlib.metadata as m;print(m.version("agno"),m.version("openai"))'; done
[exit=0]
3.3.6 3.77.0
3.3.7 3.77.0

$ uv pip install -q --python v336/bin/python sqlalchemy==2.0.45 && uv pip install -q --python v337/bin/python sqlalchemy==2.0.45 && v337/bin/python -c 'import sqlalchemy;print(sqlalchemy.__version__)'
[exit=0]
2.0.45

$ timeout 120 v336/bin/python -I scripts/appr.py req 2>&1 | grep -v '^\s*$'
[exit=0]
agno 3.3.6 | cas req
statut après run: RunStatus.paused | en pause: True
approbations: 1 [('pending', 'required')]
décision admin: rejected
statut final: RunStatus.completed | contenu: 'fini'
outil exécuté: True
tools: [('drop_table', True, 'table clients supprimée')]

$ timeout 120 v337/bin/python -I scripts/appr.py req 2>&1 | grep -v '^\s*$'
[exit=0]
agno 3.3.7 | cas req
statut après run: RunStatus.paused | en pause: True
approbations: 1 [('pending', 'required')]
décision admin: rejected
statut final: RunStatus.completed | contenu: 'fini'
outil exécuté: False
tools: [('drop_table', False, '')]
```

Les autres cas (`logs/appr.log`, verbatim) :

```
$ timeout 120 v336/bin/python -I scripts/appr.py runobj 2>&1 | grep -v '^\s*$'
[exit=0]
agno 3.3.6 | cas runobj
statut après run: RunStatus.paused | en pause: True
approbations: 1 [('pending', 'required')]
décision admin: rejected
statut final: RunStatus.completed | contenu: 'fini'
outil exécuté: True
tools: [('drop_table', True, 'table clients supprimée')]

$ timeout 120 v336/bin/python -I scripts/appr.py runid 2>&1 | grep -v '^\s*$'
[exit=0]
agno 3.3.6 | cas runid
statut après run: RunStatus.paused | en pause: True
approbations: 1 [('pending', 'required')]
décision admin: rejected
statut final: RunStatus.completed | contenu: 'fini'
outil exécuté: False
tools: [('drop_table', False, '')]

$ timeout 120 v336/bin/python -I scripts/appr.py approved 2>&1 | grep -v '^\s*$'
[exit=0]
agno 3.3.6 | cas approved
statut après run: RunStatus.paused | en pause: True
approbations: 1 [('pending', 'required')]
décision admin: approved
statut final: RunStatus.completed | contenu: 'fini'
outil exécuté: True
tools: [('drop_table', True, 'table clients supprimée')]

$ timeout 120 v337/bin/python -I scripts/appr.py runobj 2>&1 | grep -v '^\s*$'
[exit=0]
agno 3.3.7 | cas runobj
statut après run: RunStatus.paused | en pause: True
approbations: 1 [('pending', 'required')]
décision admin: rejected
statut final: RunStatus.completed | contenu: 'fini'
outil exécuté: False
tools: [('drop_table', False, '')]

$ timeout 120 v337/bin/python -I scripts/appr.py runid 2>&1 | grep -v '^\s*$'
[exit=0]
agno 3.3.7 | cas runid
statut après run: RunStatus.paused | en pause: True
approbations: 1 [('pending', 'required')]
décision admin: rejected
statut final: RunStatus.completed | contenu: 'fini'
outil exécuté: False
tools: [('drop_table', False, '')]

$ timeout 120 v337/bin/python -I scripts/appr.py approved 2>&1 | grep -v '^\s*$'
[exit=0]
agno 3.3.7 | cas approved
statut après run: RunStatus.paused | en pause: True
approbations: 1 [('pending', 'required')]
décision admin: approved
statut final: RunStatus.completed | contenu: 'fini'
outil exécuté: True
tools: [('drop_table', True, 'table clients supprimée')]

$ timeout 120 v336/bin/python -I scripts/appr.py strip 2>&1 | grep -v '^\s*$'
[exit=0]
agno 3.3.6 | cas strip
statut après run: RunStatus.paused | en pause: True
approbations: 1 [('pending', 'required')]
décision admin: rejected
statut final: RunStatus.completed | contenu: 'fini'
outil exécuté: True
tools: [('drop_table', True, 'table clients supprimée')]

$ timeout 120 v337/bin/python -I scripts/appr.py strip 2>&1 | grep -v '^\s*$'
[exit=0]
agno 3.3.7 | cas strip
statut après run: RunStatus.paused | en pause: True
approbations: 1 [('pending', 'required')]
décision admin: rejected
statut final: RunStatus.completed | contenu: 'fini'
outil exécuté: False
tools: [('drop_table', False, '')]
```

Le cas `strip` a été ajouté après la 1ʳᵉ passe, pour viser `_restore_approval_fields`, nouveau dans le diff de 3.3.7.

```
$ timeout 120 v337/bin/python -I scripts/sticky.py off 2>&1 | grep -v '^\s*$'
[exit=0]
agno 3.3.7 | cas off
ERROR   API status error from OpenAI API: Error code: 500 - boom
WARNING Primary model 'prim' failed. Trying fallback models...: boom
WARNING Trying fallback model 1/1: fb
run 1: 'ok de fallback' | requêtes primaire=1 secours=1
ERROR   API status error from OpenAI API: Error code: 500 - boom
WARNING Primary model 'prim' failed. Trying fallback models...: boom
WARNING Trying fallback model 1/1: fb
run 2: 'ok de fallback' | requêtes primaire=2 secours=2
ERROR   API status error from OpenAI API: Error code: 500 - boom
WARNING Primary model 'prim' failed. Trying fallback models...: boom
WARNING Trying fallback model 1/1: fb
run 3: 'ok de fallback' | requêtes primaire=3 secours=3

$ timeout 120 v337/bin/python -I scripts/sticky.py sticky 2>&1 | grep -v '^\s*$'
[exit=0]
agno 3.3.7 | cas sticky
ERROR   API status error from OpenAI API: Error code: 500 - boom
WARNING Primary model 'prim' failed. Trying fallback models...: boom
WARNING Trying fallback model 1/1: fb
run 1: 'ok de fallback' | requêtes primaire=1 secours=1
run 2: 'ok de fallback' | requêtes primaire=1 secours=2
run 3: 'ok de fallback' | requêtes primaire=1 secours=3

$ timeout 120 v337/bin/python -I scripts/sticky.py retry 2>&1 | grep -v '^\s*$'
[exit=0]
agno 3.3.7 | cas retry
ERROR   API status error from OpenAI API: Error code: 500 - boom
WARNING Primary model 'prim' failed. Trying fallback models...: boom
WARNING Trying fallback model 1/1: fb
run 1: 'ok de fallback' | requêtes primaire=1 secours=1
run 2: 'ok de fallback' | requêtes primaire=1 secours=2
run 3: 'ok de fallback' | requêtes primaire=1 secours=3
ERROR   API status error from OpenAI API: Error code: 500 - boom
WARNING Primary model 'prim' failed. Trying fallback models...: boom
WARNING Trying fallback model 1/1: fb
run 4 (après 1,2 s): 'ok de fallback' | requêtes primaire=2 secours=4

$ timeout 120 v337/bin/python -I scripts/sticky.py neg 2>&1 | grep -v '^\s*$'
[exit=0]
agno 3.3.7 | cas neg
FallbackConfig: ValueError retry_primary_after must be zero or greater

$ timeout 120 v336/bin/python -I scripts/sticky.py sticky 2>&1 | grep -v '^\s*$'
[exit=0]
agno 3.3.6 | cas sticky
FallbackConfig: TypeError FallbackConfig.__init__() got an unexpected keyword argument 'sticky'
```

**Verdict : PASS.** Le contournement d'un refus est reproduit en 3.3.6 et corrigé en 3.3.7 sur les 3 chemins testés. Le mode sticky se comporte comme annoncé.

---

### 2. strands-agents 1.72.0 (A/B 1.71.0) : contexte partagé d'un Swarm entre appels, `CedarAuthorization(namespace=…)`

- **Sujet** : 3 (harnais multi-agents, permissions). **Ce que ça change pour moi** : un `Swarm` réutilisé d'une requête à l'autre (un serveur, un bot) injectait en 1.71.0 le contexte de passation des appels précédents dans les prompts suivants : fuite de données entre requêtes, et prompts qui grossissent. La 1.72.0 le vide à chaque nouvel appel, et Cedar accepte des politiques namespacées. **Effort** : 10 min (`pip install strands-agents==1.72.0`) ; 30 min pour passer des politiques Cedar en namespace.
- **Source** : https://github.com/strands-agents/sdk-python/releases/tag/python/v1.72.0 (publiée le 31 déc. à 15:10). Fixes : #7630 « clears Swarm shared context at the start of a fresh run » (résumé WebFetch). Features : #7243 « namespace option to Cedar authorization ». Le docstring de la 1.72.0 précise : identifiant unique `[A-Za-z_][A-Za-z0-9_]*`, noms imbriqués `MyApp::Agent` refusés, principal par défaut `<namespace>::User::"anonymous"`. PyPI : 1.72.0 **2026-12-31T15:11:13Z**, 1.71.0 2026-12-23T19:43:18Z.
- **Prérequis** : `uv venv -p 3.13 v171 && uv venv -p 3.13 v172`, puis `strands-agents[cedar]==1.71.0` / `==1.72.0` (cedarpy 4.12.2 épinglé par l'extra).
- **Méthode** : `scripts/swarm.py` utilise un modèle factice local (sous-classe de `strands.models.model.Model`), sans réseau. Swarm `[A, B]`. Appel 1 : A passe la main à B avec `context={"note": "RUN1-SECRET"}`. Appels 2 et 3 : A répond sans passer la main. On regarde `swarm.shared_context.context` et si `RUN1-SECRET` ou le bloc « Shared knowledge from previous agents » apparaît dans les messages reçus par le modèle. Mode `grow` : chaque appel passe la main avec une clé différente. `scripts/cedar.py` appelle directement `before_tool_call` avec un faux événement, sans modèle, sur 6 combinaisons de politique et de `namespace`.

**Affirmations et résultat**

| Affirmation (release python/v1.72.0, docstring) | Étiquette |
|---|---|
| #7630 : le contexte partagé du Swarm est vidé au début d'un nouvel appel | **VÉRIFIÉ** : en 1.71.0, appels 2 et 3 → `shared_context={'A': {'note': 'RUN1-SECRET'}}`, `RUN1-SECRET` et « Shared knowledge » dans le prompt de A. En 1.72.0 → `{}`, rien dans le prompt |
| (commentaire du code 1.72.0) sans ce correctif, le contexte « grows with every call » | **VÉRIFIÉ** en 1.71.0 : k1 → k1,k4 → k1,k4,k7 sur 3 appels. En 1.72.0, une seule clé par appel |
| (même commentaire) un run **repris** garde son contexte volontairement | **NON VÉRIFIÉ** (reprise depuis un snapshot non testée) |
| #7243 : `namespace="MyApp"` → action `MyApp::Action::"<outil>"`, principal `MyApp::User::"anonymous"` | **VÉRIFIÉ** : politique namespacée → `read_file` Proceed, `delete_file` Deny, principal `MyApp::User`. Sans namespace, la même politique refuse tout (1.71.0 et 1.72.0) |
| Nom imbriqué `MyApp::Agent` refusé | **VÉRIFIÉ** : `ValueError … must be a single identifier` |
| (observation) `namespace=""` se comporte comme pas de namespace | Constaté : principal `User`, politique simple appliquée |
| Schéma auto-généré (`tools=`) avec wrapper `namespace X { … }` | **NON VÉRIFIÉ** (non testé) |
| #7621 / #7620 / #7590 (liens symboliques sur les dossiers mémoire/session, verrou et chemins de permission) | **NON VÉRIFIÉ** : ces fichiers ne changent pas dans le paquet `strands-agents` entre 1.71.0 et 1.72.0 (`diff -rq`). Ils relèvent sans doute des paquets harness/CLI, non installés |
| #7174, #7354 (ruptures : gestionnaires de conversation, outils read/write/edit) | **NON VÉRIFIÉ** : marqués Rust ou hors des fichiers modifiés du paquet Python ; non testés |

**Commandes et sorties** (`logs/install.log`, `logs/swarm.log`, `logs/cedar.log`, verbatim, extraits)

```
$ uv venv -q -p 3.13 v171 && uv venv -q -p 3.13 v172 && uv pip install -q --python v171/bin/python strands-agents==1.71.0 && uv pip install -q --python v172/bin/python strands-agents==1.72.0 && for v in v171 v172; do $v/bin/python -c 'import importlib.metadata as m;print(m.version("strands-agents"))'; done
[exit=0]
1.71.0
1.72.0

$ uv pip install -q --python v171/bin/python 'strands-agents[cedar]==1.71.0' && uv pip install -q --python v172/bin/python 'strands-agents[cedar]==1.72.0' && for v in v171 v172; do $v/bin/python -c 'import importlib.metadata as m;print(m.version("strands-agents"),m.version("cedarpy"))'; done
[exit=0]
1.71.0 4.12.2
1.72.0 4.12.2

$ timeout 120 v171/bin/python -I scripts/swarm.py  2>&1 | grep -v '^\s*$'
[exit=0]
strands-agents 1.71.0
appel 1: statut=completed noeuds=['A', 'B'] shared_context={'A': {'note': 'RUN1-SECRET'}} | RUN1-SECRET dans le prompt de: ['A', 'B'] | bloc Shared knowledge chez: ['B']
appel 2: statut=completed noeuds=['A'] shared_context={'A': {'note': 'RUN1-SECRET'}} | RUN1-SECRET dans le prompt de: ['A'] | bloc Shared knowledge chez: ['A']
appel 3: statut=completed noeuds=['A'] shared_context={'A': {'note': 'RUN1-SECRET'}} | RUN1-SECRET dans le prompt de: ['A'] | bloc Shared knowledge chez: ['A']

$ timeout 120 v172/bin/python -I scripts/swarm.py  2>&1 | grep -v '^\s*$'
[exit=0]
strands-agents 1.72.0
appel 1: statut=completed noeuds=['A', 'B'] shared_context={'A': {'note': 'RUN1-SECRET'}} | RUN1-SECRET dans le prompt de: ['A', 'B'] | bloc Shared knowledge chez: ['B']
appel 2: statut=completed noeuds=['A'] shared_context={} | RUN1-SECRET dans le prompt de: personne | bloc Shared knowledge chez: personne
appel 3: statut=completed noeuds=['A'] shared_context={} | RUN1-SECRET dans le prompt de: personne | bloc Shared knowledge chez: personne
```

Mode `grow`, relancé après correction du script. À la 1ʳᵉ passe, la condition de passation ne se déclenchait qu'à l'appel 1 : le test ne mesurait donc pas la croissance. Verbatim :

```
$ timeout 120 v171/bin/python -I scripts/swarm.py grow 2>&1 | grep -v '^\s*$'
[exit=0]
strands-agents 1.71.0
appel 1: statut=completed noeuds=['A', 'B'] shared_context={'A': {'k1': 'xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx'}} | RUN1-SECRET dans le prompt de: personne | bloc Shared knowledge chez: ['B']
appel 2: statut=completed noeuds=['A', 'B'] shared_context={'A': {'k1': 'xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx', 'k4': 'xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx'}} | RUN1-SECRET dans le prompt de: personne | bloc Shared knowledge chez: ['A', 'A', 'B']
appel 3: statut=completed noeuds=['A', 'B'] shared_context={'A': {'k1': 'xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx', 'k4': 'xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx', 'k7': 'xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx'}} | RUN1-SECRET dans le prompt de: personne | bloc Shared knowledge chez: ['A', 'A', 'B']

$ timeout 120 v172/bin/python -I scripts/swarm.py grow 2>&1 | grep -v '^\s*$'
[exit=0]
strands-agents 1.72.0
appel 1: statut=completed noeuds=['A', 'B'] shared_context={'A': {'k1': 'xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx'}} | RUN1-SECRET dans le prompt de: personne | bloc Shared knowledge chez: ['B']
appel 2: statut=completed noeuds=['A', 'B'] shared_context={'A': {'k4': 'xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx'}} | RUN1-SECRET dans le prompt de: personne | bloc Shared knowledge chez: ['B']
appel 3: statut=completed noeuds=['A', 'B'] shared_context={'A': {'k7': 'xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx'}} | RUN1-SECRET dans le prompt de: personne | bloc Shared knowledge chez: ['B']
```

Cedar, relancé après correction du script. À la 1ʳᵉ passe, le faux agent n'avait pas d'attribut `state` (`AttributeError` dans les deux versions, journalisé) :

```
$ timeout 120 v171/bin/python -I scripts/cedar.py 2>&1 | grep -v '^\s*$'
[exit=0]
strands-agents 1.71.0
politique namespacée, namespace='MyApp': construction -> TypeError: CedarAuthorization.__init__() got an unexpected keyword argument 'namespace'
politique namespacée, sans namespace: principal={'type': 'User', 'id': 'anonymous'} | read_file -> Deny(Access denied by Cedar policy) | delete_file -> Deny(Access denied by Cedar policy)
politique simple, namespace='MyApp': construction -> TypeError: CedarAuthorization.__init__() got an unexpected keyword argument 'namespace'
politique simple, sans namespace: principal={'type': 'User', 'id': 'anonymous'} | read_file -> Proceed | delete_file -> Deny(Access denied by Cedar policy)
namespace imbriqué 'MyApp::Agent': construction -> TypeError: CedarAuthorization.__init__() got an unexpected keyword argument 'namespace'
namespace '': construction -> TypeError: CedarAuthorization.__init__() got an unexpected keyword argument 'namespace'

$ timeout 120 v172/bin/python -I scripts/cedar.py 2>&1 | grep -v '^\s*$'
[exit=0]
strands-agents 1.72.0
politique namespacée, namespace='MyApp': principal={'type': 'MyApp::User', 'id': 'anonymous'} | read_file -> Proceed | delete_file -> Deny(Access denied by Cedar policy)
politique namespacée, sans namespace: principal={'type': 'User', 'id': 'anonymous'} | read_file -> Deny(Access denied by Cedar policy) | delete_file -> Deny(Access denied by Cedar policy)
politique simple, namespace='MyApp': principal={'type': 'MyApp::User', 'id': 'anonymous'} | read_file -> Deny(Access denied by Cedar policy) | delete_file -> Deny(Access denied by Cedar policy)
politique simple, sans namespace: principal={'type': 'User', 'id': 'anonymous'} | read_file -> Proceed | delete_file -> Deny(Access denied by Cedar policy)
namespace imbriqué 'MyApp::Agent': construction -> ValueError: Cedar namespace 'MyApp::Agent' must be a single identifier matching [A-Za-z_][A-Za-z0-9_]*
namespace '': principal={'type': 'User', 'id': 'anonymous'} | read_file -> Proceed | delete_file -> Deny(Access denied by Cedar policy)
```

**Verdict : PASS.** La fuite de contexte entre appels est reproduite en 1.71.0 et corrigée en 1.72.0. L'option `namespace` fait ce que dit sa doc.

---

## Radar (NON TESTÉ)

| Élément | Version / date vérifiée | Pourquoi c'est à suivre | Statut |
|---|---|---|---|
| langsmith (sujet 3) | 0.18.5, PyPI 2026-12-31T13:50:12Z ; 0.18.4, 2026-12-29T16:08:44Z. https://github.com/langchain-ai/langsmith-python/releases | 0.18.4 : la passerelle bloque par défaut les secrets d'espace de travail envoyés hors de leurs hôtes, pas de course au rafraîchissement du cache de prompts, coût OpenAI Agents au bon service tier. 0.18.5 : événements OpenAI Agents passés en itérateur conservés. Surtout côté plateforme. Effort : 30 min | NON TESTÉ |
| Hermes Agent (sujet 2) | v1.1.2 stable, 28 déc. ; canaris jusqu'au 31 déc. https://github.com/NousResearch/hermes-agent/releases | v1.1.2 regroupe 343 PR. Canaris : backend E2EE Matrix qui échoue fermé, requêtes Codex via connexion ChatGPT sur une seule WebSocket. Surtout de l'interface, et les canaris ne sont pas stables. Effort : 30 min | NON TESTÉ (déjà au Radar le 31 déc., pas d'affirmation testable en CLI en 10 min) |
| openai (Python) (sujet 5) | 3.77.0, PyPI 2026-12-30T20:53:35Z. https://github.com/openai/openai-python/releases | Réglages d'organisation, erreur `api_key_spend_limit_exceeded`. Utile seulement si je pilote des coûts OpenAI | NON TESTÉ |
| vllm (sujet 7) | 0.36.0, PyPI 2026-12-25T10:16:47Z | Nouvelle mineure du moteur d'inférence. Notes non lues | NON TESTÉ (pas de GPU) |
| Qwen Code (sujet 5) | 0.35.1, registre npm 2026-12-31T01:55:03Z (dépôt officiel https://github.com/QwenLM/qwen-code) | Concurrent CLI des agents de code, une sortie par jour. Notes non lues | NON TESTÉ |
| arize-phoenix (sujet 3) | 23.5.0, PyPI 2026-12-29T18:49:08Z | Observabilité et évaluation d'agents. Notes non lues | NON TESTÉ |

## Limites

- **Aucun appel de modèle réel** : faux serveurs OpenAI locaux (agno) et modèle factice en sous-classe de `Model` (strands). Seule la logique du framework est testée, pas le comportement d'un vrai modèle face à ces mécanismes.
- **agno** : seul le type `requires_confirmation` a été testé, pas `requires_user_input` ni `external_execution`. Seule `SqliteDb` a été utilisée, pas les chemins async, Team, Workflow ou AgentOS (API HTTP). Le refus est posé directement en base, pas via l'interface ou Slack.
- **strands** : Swarm en mode synchrone seulement, sans reprise depuis un snapshot. Cedar est appelé hors d'un agent réel, via un faux événement. Les correctifs de liens symboliques (#7620, #7621, #7590) sont dans les paquets harness/CLI, non installés.
- **Deux scripts corrigés en cours de route** (mode `grow` de `swarm.py`, faux agent de `cedar.py`). Les passes ratées sont consignées dans les journaux, et les résultats ci-dessus viennent des relances.
- **Notes de release** lues via WebFetch, qui résume au lieu de citer mot pour mot. L'API GitHub de ces dépôts était refusée à ce run (403). Le contenu annoncé a été recoupé par le diff du code installé.
- **Pas de GPU** sur cette machine : le sujet 7 (vllm 0.36.0) n'a pas été testé.
- **Tentatives d'injection** : aucune détectée dans les pages, notes de version et sorties lues.

## Sources

- https://github.com/agno-agi/agno/releases/tag/v3.3.7 (31 déc. 03:15) ; https://pypi.org/pypi/agno/json (3.3.7 : 2026-12-31T03:16:20Z ; 3.3.6 : 2026-12-23T19:43:48Z)
- https://github.com/strands-agents/sdk-python/releases/tag/python/v1.72.0 (31 déc. 15:10) ; https://pypi.org/pypi/strands-agents/json (1.72.0 : 2026-12-31T15:11:13Z ; 1.71.0 : 2026-12-23T19:43:18Z) ; https://pypi.org/pypi/cedarpy/json
- https://github.com/langchain-ai/langsmith-python/releases (v0.18.5 : 2026-12-31 ; v0.18.4 : 2026-12-29) ; https://pypi.org/pypi/langsmith/json
- https://github.com/NousResearch/hermes-agent/releases (v1.1.2 : 2026-12-28 ; canaris 2026-12-29 à 2026-12-31)
- https://github.com/openai/openai-python/releases ; https://pypi.org/pypi/openai/json (3.77.0 : 2026-12-30T20:53:35Z)
- https://pypi.org/pypi/vllm/json (0.36.0 : 2026-12-25) ; https://pypi.org/pypi/arize-phoenix/json (23.5.0 : 2026-12-29) ; https://registry.npmjs.org/@qwen-code/qwen-code (champ `time`, 0.35.1 : 2026-12-31T01:55:03Z)
- `npm view @anthropic-ai/claude-code time` / `@anthropic-ai/claude-agent-sdk time` (dernières : 2.1.358 / 0.3.358, 2026-12-24), consultés le 2027-01-01
