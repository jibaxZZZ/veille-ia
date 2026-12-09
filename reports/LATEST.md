# Veille IA — 2026-12-09

## TL;DR

- **Run du 2026-12-09** (fenêtre du 2026-12-02 au 2026-12-09) : **8 éléments détectés, 3 testés (3 PASS), 5 au Radar.** Tests A/B contre la version précédente, hors réseau, sans vraie API.
- **Claude Code 2.1.340 : PASS.** En `acceptEdits`, `mv` n'est plus accepté seul : `claude -p` refuse (« This command requires approval »), même dans `mkdir d && mv …` où rien ne s'exécute. `--allowedTools 'Bash(mv *)'` rétablit. Une skill au frontmatter de plus de 64 Ko n'est plus chargée, sans avertissement en `-p`.
- **Claude Agent SDK TypeScript 0.3.340 : PASS.** En `acceptEdits`, `mv` passe maintenant par `canUseTool` (allow → exécuté, deny → bloqué). Sans callback, il est refusé sans exception et `is_error` reste false. La dépréciation du MCP SDK v1 n'émet aucun signal à l'exécution ni dans les types.
- **LangGraph 1.3.0 : PASS.** `stream()` sync avec `max_concurrency=1` bloquait (>10 s) en 1.2.25 en `custom` et `subgraphs=True`, et se termine maintenant. Les messages d'entrée sans id reçoivent `uuid5(run_id, "input:messages:i")`, mais pas les `HumanMessage` (déjà dotés d'un id `lc_…`). Python 3.10 n'est plus supporté.
- Aucune tentative d'injection relevée. Pas de GPU, donc aucun test de performance.

## Contexte et choix faits sans validation humaine

- **Répertoire de travail** : `/tmp/veille-work-2026-12-09/<élément>/` (`cc`, `sdk`, `lg`). Les commandes passent par le wrapper `bin/run <journal> "<commande>"`. Il consigne la commande, le code de sortie `[exit=…]` **de la commande shell entière** et la sortie tronquée à 40 lignes. Le code du programme testé est affiché à part (`cli_exit=…`, `node_exit=…`).
- **Machine** : Linux x86_64, Node v22 (`/opt/node22/bin`), uv, Python 3.12 dans les venvs LangGraph (`uv venv -p 3.12`), Python 3 système (`python3 -I`) pour les faux serveurs. Pas de GPU.
- **Isolation** : CLI et SDK tournent sous `env -i HOME=<répertoire temporaire> PATH=…`, avec un faux endpoint `/v1/messages` local. Les scripts Python tournent avec `-I`. Aucune variable d'environnement de la machine n'est lue. La clé (`fausse-cle-test`) est une chaîne factice.
- **Détection** : versions et dates tirées des registres officiels (`npm view <paquet> time --json`, API JSON de PyPI, `git ls-remote --tags`). Notes lues dans les `CHANGELOG.md` officiels (`raw.githubusercontent.com`) et sur la page de release GitHub de LangGraph. L'API GitHub (`gh api`) est refusée pour ces dépôts dans cette session. Les détails des PR LangGraph #10018 et #9991 viennent donc des pages des PR, lues via un outil de résumé : leur contenu exact est **NON VÉRIFIÉ** mot à mot, mais chaque comportement repris a été testé.
- **Sélection** : deux éléments touchent un changement de comportement par défaut des routines non surveillées en `acceptEdits` (sujets 1 et 3) : Claude Code côté CLI, SDK TS côté `canUseTool`. Le troisième est une version mineure de LangGraph (sujet 2) qui corrige un blocage et change les ids. Hermes Agent : pas de nouveau tag depuis v0.23.6 (déjà testé).
- **B5** : aucun des trois n'est dans `tested.md` à ces versions. Le SDK TS 0.3.340 embarque la parité avec la CLI 2.1.340 ; le test SDK vise le chemin `canUseTool`, absent du test CLI.
- **Scripts** : copie exacte dans [`reports/scripts-2026-12-09/`](scripts-2026-12-09/). Pour refaire un test, copie `run` dans `/tmp/veille-work-2026-12-09/bin/` et chaque dossier dans `/tmp/veille-work-2026-12-09/<élément>/scripts/`, puis crée `logs/` (et `proj/` pour `cc` et `sdk`).
- **Durée** : environ 35 minutes de tests, installations comprises, sous la limite de 45 minutes. Le plus long, les 6 cas de blocage LangGraph, a duré environ 3 min 30, sous les 10 minutes.

---

## Tests

### 1. Claude Code 2.1.340 — `mv` hors de `acceptEdits`, frontmatter de skill limité à 64 Ko

- **Sujet** : 1 (Claude Code, scheduled tasks) et 3 (permissions). **Ce que ça change pour moi** : une routine en `acceptEdits` qui renomme ou déplace des fichiers échoue maintenant en silence (exit 0, action refusée). Il faut ajouter `Bash(mv *)` par `--allowedTools`, car une règle dans `.claude/settings.json` est ignorée tant que l'espace de travail n'a pas été approuvé. **Effort** : ~15 min pour relire mes routines `acceptEdits` et ajouter la règle.
- **Source** : https://github.com/anthropics/claude-code/blob/main/CHANGELOG.md, section `2.1.340` : « Changed accept edits mode to ask before every `mv`; headless, background and scheduled runs in that mode now need an allow rule such as `Bash(mv *)` », « Changed skills, commands, and agents from a project or plugin to not load if the frontmatter at the top of their file is over 64 KB; `/status` names the file », « Added warnings when […] `claude -p` can't save its transcript ». Date vérifiée sur npm : `@anthropic-ai/claude-code` 2.1.340 publiée le 2026-12-08T20:08:00Z (2.1.339 : 2026-12-07T19:41:41Z).
- **Prérequis** : `npm install @anthropic-ai/claude-code@2.1.339` et `@2.1.340` dans `/tmp/veille-work-2026-12-09/cc/v<v>/`. `scripts/mock_api.py` : faux `/v1/messages` SSE sur le port 18981. Le 1er appel renvoie un `tool_use` Bash avec la commande de `MOCKCMD`, les suivants le texte `FIN-DU-MOCK`. Chaque requête consigne le dernier `tool_result` et, avec `MOCKGREP`, la présence de marqueurs dans le corps. `scripts/case.sh` crée un projet contenant `a.txt`, lance `claude -p`, puis liste le projet.

`mv` en `acceptEdits`, A/B :

```
$ cd /tmp/veille-work-2026-12-09/cc && MOCKCMD='mv a.txt b.txt' scripts/case.sh 2.1.339 -p --permission-mode acceptEdits --model claude-opus-4-8 'renomme'
[exit=0]
FIN-DU-MOCK
cli_exit=0
fichiers projet: b.txt 
--- requetes faux serveur:
POST n=1 tool_results=0 dernier_tool_result=''
POST n=2 tool_results=1 dernier_tool_result='(Bash completed with no output)'

$ cd /tmp/veille-work-2026-12-09/cc && MOCKCMD='mv a.txt b.txt' scripts/case.sh 2.1.340 -p --permission-mode acceptEdits --model claude-opus-4-8 'renomme'
[exit=0]
FIN-DU-MOCK
cli_exit=0
fichiers projet: a.txt 
--- requetes faux serveur:
POST n=1 tool_results=0 dernier_tool_result=''
POST n=2 tool_results=1 dernier_tool_result='This command requires approval'
```

Règle d'autorisation sur 2.1.340, par fichier de projet puis par `--allowedTools` :

```
$ cd /tmp/veille-work-2026-12-09/cc && MOCKCMD='mv a.txt b.txt' SETTINGS='{"permissions":{"allow":["Bash(mv *)"]}}' scripts/case.sh 2.1.340 -p --permission-mode acceptEdits --model claude-opus-4-8 'renomme'
[exit=0]
Ignoring 1 permissions.allow entry from .claude/settings.json: this workspace has not been trusted. Run Claude Code interactively here once and accept the trust dialog, or set projects["/tmp/veille-work-2026-12-09/cc/proj/p-963"].hasTrustDialogAccepted: true in /tmp/veille-work-2026-12-09/cc/home-96
FIN-DU-MOCK
cli_exit=0
fichiers projet: a.txt 
--- requetes faux serveur:
POST n=1 tool_results=0 dernier_tool_result=''
POST n=2 tool_results=1 dernier_tool_result='This command requires approval'

$ cd /tmp/veille-work-2026-12-09/cc && MOCKCMD='mv a.txt b.txt' scripts/case.sh 2.1.340 -p --permission-mode acceptEdits --allowedTools 'Bash(mv *)' --model claude-opus-4-8 'renomme'
[exit=0]
FIN-DU-MOCK
cli_exit=0
fichiers projet: b.txt 
--- requetes faux serveur:
POST n=1 tool_results=0 dernier_tool_result=''
POST n=2 tool_results=1 dernier_tool_result='(Bash completed with no output)'
```

(La 1re ligne de sortie est coupée à 300 caractères par `case.sh`.)

Autres commandes de fichiers, A/B. La sortie est filtrée par `| grep -E '^\$|exit|fichiers|n=2'` : seules la commande, les codes de sortie, le contenu du projet et la 2e requête restent. Chaque commande a la forme `cd /tmp/veille-work-2026-12-09/cc && MOCKCMD='<cmd>' scripts/case.sh <v> -p --permission-mode acceptEdits --model claude-opus-4-8 'go'` :

```
$ … MOCKCMD='mkdir d' … 2.1.339 …          [exit=0] cli_exit=0  fichiers projet: a.txt d    n=2 '(Bash completed with no output)'
$ … MOCKCMD='mkdir d' … 2.1.340 …          [exit=0] cli_exit=0  fichiers projet: a.txt d    n=2 '(Bash completed with no output)'
$ … MOCKCMD='cp a.txt c.txt' … 2.1.339 …   [exit=0] cli_exit=0  fichiers projet: a.txt c.txt n=2 '(Bash completed with no output)'
$ … MOCKCMD='cp a.txt c.txt' … 2.1.340 …   [exit=0] cli_exit=0  fichiers projet: a.txt c.txt n=2 '(Bash completed with no output)'
$ … MOCKCMD='touch t.txt' … 2.1.339 …      [exit=0] cli_exit=0  fichiers projet: a.txt t.txt n=2 '(Bash completed with no output)'
$ … MOCKCMD='touch t.txt' … 2.1.340 …      [exit=0] cli_exit=0  fichiers projet: a.txt t.txt n=2 '(Bash completed with no output)'
$ … MOCKCMD='mkdir d && mv a.txt d/' … 2.1.339 …  [exit=0] cli_exit=0  fichiers projet: d   n=2 '(Bash completed with no output)'
$ … MOCKCMD='mkdir d && mv a.txt d/' … 2.1.340 …  [exit=0] cli_exit=0  fichiers projet: a.txt
POST n=2 tool_results=1 dernier_tool_result='This Bash command contains multiple operations. The following part requires approval: mv a.txt d/'
```

(Chaque ligne regroupe les 4 lignes filtrées d'un même run ; texte des lignes inchangé.)

Frontmatter de skill. `scripts/mkskills.sh` crée trois skills de projet : `petite-skill` (54 o), `limite-skill` (64 062 o, sous 65 536) et `grosse-skill` (70 062 o). Chacune porte un marqueur dans sa `description`, cherché dans les requêtes :

```
$ cd /tmp/veille-work-2026-12-09/cc && SKILLS=1 MOCKCMD='true' MOCKGREP=MARQUEUR-PETITE,MARQUEUR-LIMITE,MARQUEUR-GROSSE scripts/case.sh 2.1.339 -p --model claude-opus-4-8 'go'
[exit=0]
grosse-skill: frontmatter=70062 octets
limite-skill: frontmatter=64062 octets
petite-skill: frontmatter=54 octets
FIN-DU-MOCK
cli_exit=0
fichiers projet: a.txt 
--- requetes faux serveur:
POST n=1 tool_results=0 dernier_tool_result=''
   corps contient 'MARQUEUR-PETITE': True
   corps contient 'MARQUEUR-LIMITE': True
   corps contient 'MARQUEUR-GROSSE': True
POST n=2 tool_results=1 dernier_tool_result='(Bash completed with no output)'
   corps contient 'MARQUEUR-PETITE': True
   corps contient 'MARQUEUR-LIMITE': True
   corps contient 'MARQUEUR-GROSSE': True

$ cd /tmp/veille-work-2026-12-09/cc && SKILLS=1 MOCKCMD='true' MOCKGREP=MARQUEUR-PETITE,MARQUEUR-LIMITE,MARQUEUR-GROSSE scripts/case.sh 2.1.340 -p --model claude-opus-4-8 'go'
[exit=0]
grosse-skill: frontmatter=70062 octets
limite-skill: frontmatter=64062 octets
petite-skill: frontmatter=54 octets
FIN-DU-MOCK
cli_exit=0
fichiers projet: a.txt 
--- requetes faux serveur:
POST n=1 tool_results=0 dernier_tool_result=''
   corps contient 'MARQUEUR-PETITE': True
   corps contient 'MARQUEUR-LIMITE': True
   corps contient 'MARQUEUR-GROSSE': False
POST n=2 tool_results=1 dernier_tool_result='(Bash completed with no output)'
   corps contient 'MARQUEUR-PETITE': True
   corps contient 'MARQUEUR-LIMITE': True
   corps contient 'MARQUEUR-GROSSE': False
```

Avertissement de transcript non enregistré. Tentative : `~/.claude/projects` remplacé par un fichier ordinaire (`BLOCKTRANSCRIPT=1`). Aucun avertissement dans les deux versions :

```
$ cd /tmp/veille-work-2026-12-09/cc && BLOCKTRANSCRIPT=1 MOCKCMD='true' scripts/case.sh 2.1.340 -p --model claude-opus-4-8 'go'
[exit=0]
FIN-DU-MOCK
cli_exit=0
fichiers projet: a.txt 
--- requetes faux serveur:
POST n=1 tool_results=0 dernier_tool_result=''
POST n=2 tool_results=1 dernier_tool_result='(Bash completed with no output)'
```

(Même sortie avec 2.1.339, et avec `--output-format json` dans les deux versions : JSON de résultat normal, `cli_exit=0`.)

| Affirmation (CHANGELOG 2.1.340) | Étiquette | Observation |
|---|---|---|
| `acceptEdits` demande avant chaque `mv` ; en headless il faut une règle comme `Bash(mv *)` | **VÉRIFIÉ** | 2.1.339 : `mv` exécuté ; 2.1.340 : « This command requires approval », `a.txt` intact ; `--allowedTools 'Bash(mv *)'` → exécuté |
| (constat) `mv` dans une commande composée bloque toute la commande | **VÉRIFIÉ** | `mkdir d && mv a.txt d/` : rien d'exécuté en 2.1.340 (pas de `d`) |
| (constat) `mkdir`, `cp`, `touch` restent acceptés | **VÉRIFIÉ** | identiques en 2.1.339 et 2.1.340 |
| (constat) refus silencieux pour une routine | **VÉRIFIÉ** | `cli_exit=0` et `FIN-DU-MOCK` malgré le refus |
| (constat) règle `allow` dans `.claude/settings.json` ignorée si l'espace n'est pas approuvé | **VÉRIFIÉ** | message « Ignoring 1 permissions.allow entry … not been trusted » ; `mv` refusé |
| Skills au frontmatter > 64 Ko non chargées | **VÉRIFIÉ** | 70 062 o : chargée en 2.1.339, absente des requêtes en 2.1.340 ; 64 062 o chargée dans les deux |
| « `/status` names the file » | **NON VÉRIFIÉ** | `/status` est interactif ; aucun avertissement en `-p` (constat) |
| Avertissement quand `claude -p` ne peut pas enregistrer son transcript | **NON VÉRIFIÉ** | non reproduit avec `~/.claude/projects` en fichier ordinaire : aucun avertissement, mais la condition qui déclenche l'avertissement n'est peut-être pas celle-là |

**Verdict : PASS** — les deux changements de comportement sont reproduits en A/B ; l'avertissement de transcript n'a pas été déclenché (NON VÉRIFIÉ, pas un échec avéré).

### 2. Claude Agent SDK TypeScript 0.3.340 — `mv` routé vers `canUseTool`, dépréciation MCP SDK v1

- **Sujet** : 1 (Agent SDK) et 3 (permissions). **Ce que ça change pour moi** : dans un harnais SDK en `acceptEdits`, chaque `mv` passe maintenant par mon `canUseTool`, et sans callback il est refusé sans exception (`is_error: false`). Un run peut donc « réussir » sans avoir rien déplacé. Pour le MCP SDK v2 (release prévue au moins 7 jours plus tard), aucun signal n'existe encore à l'exécution : il faut ajouter `@modelcontextprotocol/sdk` à mes propres dépendances dès maintenant si je l'importe. **Effort** : ~15 min (règle `Bash(mv *)` ou logique dans `canUseTool`) ; ~10 min pour déclarer la dépendance MCP.
- **Source** : https://github.com/anthropics/claude-agent-sdk-typescript/blob/main/CHANGELOG.md, section `0.3.340` : « Changed the `acceptEdits` permission mode to no longer cover `mv`: it goes to `canUseTool` unless a rule such as `Bash(mv *)` allows it », « Deprecated the peer dependency `@modelcontextprotocol/sdk` (MCP SDK v1): a 0.3.x release, 7 days or more after this one, replaces it with `@modelcontextprotocol/server` `^2.3.0` », « Deprecated the MCP SDK v1 server in `createSdkMcpServer().instance` […] `createSdkMcpServer({ name, tools })` and `tool()` keep their arguments ». Date vérifiée sur npm : `@anthropic-ai/claude-agent-sdk` 0.3.340 publiée le 2026-12-08T20:09:49Z (0.3.339 : 2026-12-07T19:44:32Z).
- **Prérequis** : `npm install @anthropic-ai/claude-agent-sdk@0.3.339` et `@0.3.340` dans `/tmp/veille-work-2026-12-09/sdk/v<v>/`. `scripts/mock_api.py` est le même faux serveur que pour Claude Code, sur le port 18991. `scripts/mv.mjs` lance `query()` en `permissionMode: "acceptEdits"`, `settingSources: []`. `CB=allow|deny` ajoute un `canUseTool` qui consigne son appel ; `RULE=1` ajoute `allowedTools: ["Bash(mv *)"]`. `scripts/case.sh <v>` crée le projet avec `a.txt`.

```
$ cd /tmp/veille-work-2026-12-09/sdk && MOCKCMD='mv a.txt b.txt' CB=allow scripts/case.sh 0.3.339
[exit=0]
result: {"subtype":"success","is_error":false,"permission_denials":[]}
canUseTool appels: 0 | query() a leve: non
node_exit=0
fichiers projet: b.txt 
--- requetes faux serveur:
POST n=1 tool_results=0 dernier_tool_result=''
POST n=2 tool_results=1 dernier_tool_result='(Bash completed with no output)'

$ cd /tmp/veille-work-2026-12-09/sdk && MOCKCMD='mv a.txt b.txt' CB=allow scripts/case.sh 0.3.340
[exit=0]
canUseTool appele: Bash "mv a.txt b.txt" suggestions= [{"type":"addRules","rules":[{"toolName":"Bash","ruleContent":"mv a.txt b.txt"}],"behavior":"allow","destination":"localSettings"}]
result: {"subtype":"success","is_error":false,"permission_denials":[]}
canUseTool appels: 1 | query() a leve: non
node_exit=0
fichiers projet: b.txt 
--- requetes faux serveur:
POST n=1 tool_results=0 dernier_tool_result=''
POST n=2 tool_results=1 dernier_tool_result='(Bash completed with no output)'

$ cd /tmp/veille-work-2026-12-09/sdk && MOCKCMD='mv a.txt b.txt' CB=deny scripts/case.sh 0.3.340
[exit=0]
canUseTool appele: Bash "mv a.txt b.txt" suggestions= [{"type":"addRules","rules":[{"toolName":"Bash","ruleContent":"mv a.txt b.txt"}],"behavior":"allow","destination":"localSettings"}]
result: {"subtype":"success","is_error":false,"permission_denials":[{"tool_name":"Bash","tool_use_id":"toolu_m1","tool_input":{"command":"mv a.txt b.txt","description":"test"}}]}
canUseTool appels: 1 | query() a leve: non
node_exit=0
fichiers projet: a.txt 
--- requetes faux serveur:
POST n=1 tool_results=0 dernier_tool_result=''
POST n=2 tool_results=1 dernier_tool_result="refuse par l'humain factice"

$ cd /tmp/veille-work-2026-12-09/sdk && MOCKCMD='mv a.txt b.txt' scripts/case.sh 0.3.340
[exit=0]
result: {"subtype":"success","is_error":false,"permission_denials":[{"tool_name":"Bash","tool_use_id":"toolu_m1","tool_input":{"command":"mv a.txt b.txt","description":"test"}}]}
canUseTool appels: 0 | query() a leve: non
node_exit=0
fichiers projet: a.txt 
--- requetes faux serveur:
POST n=1 tool_results=0 dernier_tool_result=''
POST n=2 tool_results=1 dernier_tool_result='This command requires approval'

$ cd /tmp/veille-work-2026-12-09/sdk && MOCKCMD='mv a.txt b.txt' CB=allow RULE=1 scripts/case.sh 0.3.340
[exit=0]
result: {"subtype":"success","is_error":false,"permission_denials":[]}
canUseTool appels: 0 | query() a leve: non
node_exit=0
fichiers projet: b.txt 
--- requetes faux serveur:
POST n=1 tool_results=0 dernier_tool_result=''
POST n=2 tool_results=1 dernier_tool_result='(Bash completed with no output)'
```

Dépréciation MCP SDK v1 : dépendances déclarées, signal à l'exécution, marqueurs dans les types :

```
$ cd /tmp/veille-work-2026-12-09/sdk/v0.3.340 && node -e "const p=require('./node_modules/@anthropic-ai/claude-agent-sdk/package.json');console.log(p.version,'peerDependencies=',JSON.stringify(p.peerDependencies),'peerDependenciesMeta=',JSON.stringify(p.peerDependenciesMeta||{}))" && ls node_modules/@modelcontextprotocol/ && node -p "require('./node_modules/@modelcontextprotocol/sdk/package.json').version" && cat package.json | grep -A3 dependencies
[exit=0]
0.3.340 peerDependencies= {"@anthropic-ai/sdk":">=0.93.0","@modelcontextprotocol/sdk":"^1.29.0","zod":"^4.0.0"} peerDependenciesMeta= {}
sdk
1.32.2
  "dependencies": {
    "@anthropic-ai/claude-agent-sdk": "^0.3.340"
  }
}

$ cd /tmp/veille-work-2026-12-09/sdk && node scripts/mcp.mjs /tmp/veille-work-2026-12-09/sdk/v0.3.339
[exit=0]
type: sdk | instance: ID | a server.connect: function

$ cd /tmp/veille-work-2026-12-09/sdk && node scripts/mcp.mjs /tmp/veille-work-2026-12-09/sdk/v0.3.340
[exit=0]
type: sdk | instance: BD | a server.connect: function

$ cd /tmp/veille-work-2026-12-09/sdk/v0.3.340/node_modules/@anthropic-ai/claude-agent-sdk && grep -n -i 'deprecated.\{0,160\}\(modelcontextprotocol\|MCP SDK\|instance\)' *.d.ts | cut -c1-260 | head -5; grep -c '@deprecated' sdk.d.ts
[exit=0]
5
```

(0.3.339 : mêmes `peerDependencies`, même MCP SDK 1.32.2 installé automatiquement comme pair, et `grep` identique : aucune ligne, 5 `@deprecated`. `mcp.mjs` capte `process.on("warning")` et `console.warn` : rien n'est émis.)

| Affirmation (CHANGELOG 0.3.340) | Étiquette | Observation |
|---|---|---|
| `acceptEdits` ne couvre plus `mv` : il va à `canUseTool` | **VÉRIFIÉ** | 0.3.339 : 0 appel, `mv` exécuté ; 0.3.340 : 1 appel avec suggestion de règle `localSettings` |
| … sauf si une règle comme `Bash(mv *)` l'autorise | **VÉRIFIÉ** | `RULE=1` : 0 appel, `mv` exécuté |
| (constat) deny bloque, sans callback refus | **VÉRIFIÉ** | `a.txt` intact ; `permission_denials` rempli, mais `is_error: false` et `query()` ne lève pas |
| Peer `@modelcontextprotocol/sdk` (v1) déprécié | **NON VÉRIFIÉ** | aucun marqueur observable : peer toujours `^1.29.0` (installé : 1.32.2), aucun avertissement à l'exécution, aucun `@deprecated` ajouté dans les `.d.ts` ; l'annonce ne figure que dans le CHANGELOG |
| `createSdkMcpServer({ name, tools })` et `tool()` gardent leurs arguments | **VÉRIFIÉ** | même appel accepté dans les deux versions, `instance.connect` présent |
| Remplacement par `@modelcontextprotocol/server` `^2.3.0` dans une release future | **NON VÉRIFIÉ** | release pas encore publiée |
| `CLAUDE_CODE_ENABLE_BG_SHELL_PRESSURE_REAP` | **NON VÉRIFIÉ** | demande une pression mémoire critique, non simulée |

**Verdict : PASS** — le routage de `mv` vers `canUseTool` est reproduit en A/B dans les 4 combinaisons ; la dépréciation MCP n'est visible que dans le CHANGELOG (NON VÉRIFIÉ).

### 3. LangGraph 1.3.0 — blocage `max_concurrency=1`, ids d'entrée dérivés du run id, fin de Python 3.10

- **Sujet** : 2 (LangGraph) et 3 (reprise sur erreur, idempotence). **Ce que ça change pour moi** : un `graph.stream()` sync avec `max_concurrency=1` et `stream_mode="custom"` ou `subgraphs=True` ne gèle plus. Avec un `run_id` UUID passé dans `configurable`, rejouer la même entrée donne les mêmes ids de message (idempotence côté serveur), mais seulement pour les entrées en dict, tuple ou chaîne. **Effort** : ~10 min (mise à jour, vérifier Python ≥ 3.11) ; ~30 min si je veux exploiter les ids dérivés dans mes reprises.
- **Source** : https://github.com/langchain-ai/langgraph/releases/tag/1.3.0, publiée le 08 Dec 22:33 UTC (année 2026 lue en pied de page). Entrées : « fix(langgraph): stop sync stream waiter from taking a max_concurrency worker (#10018) », « feat(langgraph): derive id-less input message ids from the run id (#9991) », « chore(langgraph): drop Python 3.10 support (#9977) ». Date vérifiée sur PyPI : `langgraph` 1.3.0 téléversée le 2026-12-08T22:33:03Z, `requires_python >=3.11` (1.2.25 : 2026-12-01T15:43:03Z, `>=3.10`). Détails des PR (#10018 : le waiter sync occupait un worker, d'où un blocage avec 1 worker en `messages`/`custom`/`subgraphs=True` ; #9991 : `uuid5(run_id, "input:{channel}:{index}")`, `run_id` pris dans `configurable` et devant être un UUID, avertissement et id aléatoire si l'id dérivé existe déjà) : pages https://github.com/langchain-ai/langgraph/pull/10018 et /pull/9991, lues via résumé (formulation NON VÉRIFIÉE mot à mot).
- **Prérequis** : `uv venv -p 3.12 v<v> && uv pip install -p v<v>/bin/python langgraph==<v>` pour 1.2.25 et 1.3.0 dans `/tmp/veille-work-2026-12-09/lg/` (langchain-core 1.9.2 et langgraph-checkpoint 4.3.2 dans les deux). Scripts dans `scripts/`.

Blocage, A/B. `hang.py` : graphe `a → b`, chaque nœud écrit un événement custom ; le `stream()` sync tourne dans un thread démon, abandonné après 10 s. Quand le stream bloque, le processus ne se termine pas non plus (les threads de l'exécuteur ne sont pas démons) : `timeout 60` le tue, d'où `exit=124` :

```
$ cd /tmp/veille-work-2026-12-09/lg && timeout 60 v1.2.25/bin/python -I scripts/hang.py 1 custom
[exit=124]
langgraph 1.2.25 | stream sync max_concurrency=1 custom: BLOQUE (>10 s, abandon)

$ cd /tmp/veille-work-2026-12-09/lg && timeout 60 v1.2.25/bin/python -I scripts/hang.py 1 subgraphs
[exit=124]
langgraph 1.2.25 | stream sync max_concurrency=1 subgraphs: BLOQUE (>10 s, abandon)

$ cd /tmp/veille-work-2026-12-09/lg && timeout 60 v1.2.25/bin/python -I scripts/hang.py 1 updates
[exit=0]
langgraph 1.2.25 | stream sync max_concurrency=1 updates: termine en 0.00s, 2 evenements

$ cd /tmp/veille-work-2026-12-09/lg && timeout 60 v1.3.0/bin/python -I scripts/hang.py 1 custom
[exit=0]
langgraph 1.3.0 | stream sync max_concurrency=1 custom: termine en 0.00s, 2 evenements

$ cd /tmp/veille-work-2026-12-09/lg && timeout 60 v1.3.0/bin/python -I scripts/hang.py 1 subgraphs
[exit=0]
langgraph 1.3.0 | stream sync max_concurrency=1 subgraphs: termine en 0.01s, 2 evenements

$ cd /tmp/veille-work-2026-12-09/lg && timeout 60 v1.3.0/bin/python -I scripts/hang.py 1 updates
[exit=0]
langgraph 1.3.0 | stream sync max_concurrency=1 updates: termine en 0.01s, 2 evenements
```

Premier essai (consigné), sans effet : `conc.py` lance 3 nœuds parallèles de 1 s en `stream_mode="updates"`. Les résultats sont identiques dans les deux versions : `max_concurrency` 1/2/3 → 3,01 s / 2,01 s / 1,01 s, avec un pic de 1/2/3 nœuds simultanés. `invoke` avec 2 : 2,01 s. L'effet « N−1 workers » annoncé par la PR ne se voit donc pas en mode `updates`, qui n'utilise pas le waiter. Commande type : `cd /tmp/veille-work-2026-12-09/lg && timeout 60 v<v>/bin/python -I scripts/conc.py <mc> stream`, `[exit=0]`, sortie par exemple `langgraph 1.3.0 | mode=stream max_concurrency=2 | duree=2.01s | pic simultane=2`.

Ids d'entrée (`ids.py` : `MessagesState`, `InMemorySaver`, `run_id` fixe dans `configurable`) :

```
$ cd /tmp/veille-work-2026-12-09/lg && timeout 60 v1.2.25/bin/python -I scripts/ids.py
[exit=0]
langgraph 1.2.25 langchain-core 1.9.2
0) HumanMessage('x').id a la construction: lc_529e39f8-17e9-4fe5-a228-9bd82cf547fa
1) dict + tuple sans id: [('a', 'a3c5dbf0-b433-4211-bc04-a4caf854f6b8'), ('b', 'f22c8d87-54a6-4e68-9249-929e850ec3b0')] | = uuid5 attendu: False
2) meme run_id, autre thread, id identique au 1): False
3) 2e tour t1, nouveau run_id: [('a', 'a3c5dbf0-b433-4211-bc04-a4caf854f6b8'), ('b', 'f22c8d87-54a6-4e68-9249-929e850ec3b0'), ('c', 'ed356e1f-7bda-4492-9dad-a08fbec4a88b')]
4) 3e tour t1, run_id R1 reutilise: [('a', 'a3c5dbf0-b433-4211-bc04-a4caf854f6b8'), ('b', 'f22c8d87-54a6-4e68-9249-929e850ec3b0'), ('c', 'ed356e1f-7bda-4492-9dad-a08fbec4a88b'), ('d', '2a8151cd-c560-4aac-81c4-7bcb3d1bc50f')]
5) run_id non UUID: [('e', 'f8dc0eea-0133-43ec-b20b-5fdac8084bb0')]
6) run_id de trace (config['run_id']) seulement: [('f', '45c9f149-1c40-45df-b47b-0c7d7a88d658')] | derive: False

$ cd /tmp/veille-work-2026-12-09/lg && timeout 60 v1.3.0/bin/python -I scripts/ids.py
[exit=0]
LOG WARNING langgraph.pregel._messages: Run 11111111-2222-3333-4444-555555555555 reuses an earlier run's id: the input message at messages[0] gets a random id so it does not replace that run's message.
langgraph 1.3.0 langchain-core 1.9.2
0) HumanMessage('x').id a la construction: lc_05dcccfd-08c2-4b8a-aa08-4e77a601ce5b
1) dict + tuple sans id: [('a', '862f3462-b686-5b51-9e70-fed207879811'), ('b', 'e4fcf1b3-2be7-5144-bd94-45a088ff58d8')] | = uuid5 attendu: True
2) meme run_id, autre thread, id identique au 1): True
3) 2e tour t1, nouveau run_id: [('a', '862f3462-b686-5b51-9e70-fed207879811'), ('b', 'e4fcf1b3-2be7-5144-bd94-45a088ff58d8'), ('c', 'd0d58cfc-77dc-5f11-83f9-06bb02f3ce3f')]
4) 3e tour t1, run_id R1 reutilise: [('a', '862f3462-b686-5b51-9e70-fed207879811'), ('b', 'e4fcf1b3-2be7-5144-bd94-45a088ff58d8'), ('c', 'd0d58cfc-77dc-5f11-83f9-06bb02f3ce3f'), ('d', '59b5abf8-cace-4ed6-87a1-86268efeb419')]
5) run_id non UUID: [('e', 'a06886ac-6858-45fc-8e1a-c2daf65afd4a')]
6) run_id de trace (config['run_id']) seulement: [('f', '79fec240-a872-4f54-a2aa-a191430d2b4d')] | derive: False
```

Dans une version antérieure de `ids.py`, les entrées étaient des `HumanMessage("a")`. En 1.3.0, seul le dict avait reçu l'id dérivé (`e4fcf1b3…`, index 1) ; le `HumanMessage` gardait son id `lc_…`, attribué dès la construction par langchain-core 1.9.2 (ligne `0)`). Ce même essai a révélé un piège présent dans les deux versions, isolé par `reuse.py` :

```
$ cd /tmp/veille-work-2026-12-09/lg && timeout 60 v1.2.25/bin/python -I scripts/reuse.py
[exit=0]
langgraph 1.2.25 | appels du noeud: 1 | messages: [('human', 'a'), ('ai', 'ok')]

$ cd /tmp/veille-work-2026-12-09/lg && timeout 60 v1.3.0/bin/python -I scripts/reuse.py
[exit=0]
langgraph 1.3.0 | appels du noeud: 1 | messages: [('human', 'a'), ('ai', 'ok')]
```

(Deux `invoke` consécutifs sur le même thread avec le même `configurable.run_id` : le 2e est ignoré sans erreur, l'entrée `b` est perdue et le nœud n'est appelé qu'une fois.)

Python 3.10 :

```
$ cd /tmp/veille-work-2026-12-09/lg && uv pip compile --python-version 3.10 --no-header - <<< 'langgraph==1.3.0' 2>&1 | head -8
[exit=0]
warning: The `UV_NATIVE_TLS` environment variable is deprecated and will be removed in a future release. Use `UV_SYSTEM_CERTS` instead.
Downloading cpython-3.10.20-linux-x86_64-gnu (download) (28.1MiB)
 Downloaded cpython-3.10.20-linux-x86_64-gnu (download)
  × No solution found when resolving dependencies:
  ╰─▶ Because the requested Python version (>=3.10) does not satisfy
      Python>=3.11 and langgraph==1.3.0 depends on Python>=3.11, we can
      conclude that langgraph==1.3.0 cannot be used.
      And because you require langgraph==1.3.0, we can conclude that your

$ cd /tmp/veille-work-2026-12-09/lg && uv pip compile --python-version 3.10 --no-header - <<< 'langgraph' 2>&1 | grep -E '^langgraph=='
[exit=0]
langgraph==1.2.25

$ cd /tmp/veille-work-2026-12-09/lg && uv pip compile --python-version 3.11 --no-header - <<< 'langgraph' 2>&1 | grep -E '^langgraph=='
[exit=0]
langgraph==1.3.0
```

(`[exit=0]` sur la 1re commande est celui de `head` en fin de tube, pas celui de uv.)

| Affirmation (release 1.3.0 / PR) | Étiquette | Observation |
|---|---|---|
| Le waiter du `stream()` sync ne prend plus de worker : plus de blocage avec `max_concurrency=1` | **VÉRIFIÉ** | `custom` et `subgraphs=True` : BLOQUÉ en 1.2.25, terminé en 1.3.0 ; `updates` OK dans les deux |
| Avec N workers, seulement N−1 tâches en parallèle (avant le correctif) | **NON VÉRIFIÉ** | testé seulement en mode `updates`, où rien ne change |
| Ids des messages d'entrée sans id dérivés du run id (`uuid5(run_id, "input:messages:i")`) | **VÉRIFIÉ** | égalité exacte en 1.3.0 pour dict et tuple ; ids aléatoires en 1.2.25 |
| Même run_id → mêmes ids, quel que soit le thread | **VÉRIFIÉ** | cas 2 : True en 1.3.0 |
| Run_id déjà utilisé sur le thread → avertissement et id aléatoire | **VÉRIFIÉ** | message `LOG WARNING … reuses an earlier run's id`, `d` reçoit un uuid4 |
| Run_id non UUID, ou seulement le `run_id` de trace → id aléatoire | **VÉRIFIÉ** | cas 5 et 6 : pas de dérivation |
| (constat) un `HumanMessage` construit n'est pas « sans id » | **VÉRIFIÉ** | langchain-core 1.9.2 lui donne un id `lc_…` à la construction ; pas de dérivation |
| (constat, les deux versions) même `run_id` sur deux runs consécutifs d'un thread : le 2e est ignoré | **VÉRIFIÉ** | `reuse.py` : 1 appel du nœud, entrée `b` absente, aucune erreur |
| Python 3.10 abandonné | **VÉRIFIÉ** | `requires_python >=3.11` ; résolution refusée en 3.10, qui retombe sur 1.2.25 |
| Optimisations de `stream_mode="messages"` (#10072, #10070), annulation v3 (#9727) | **NON VÉRIFIÉ** | non exercées |

**Verdict : PASS** — le correctif de blocage et la dérivation des ids sont reproduits en A/B ; deux limites pratiques sont documentées (`HumanMessage` déjà identifiés, run_id réutilisé).

---

## Radar (NON TESTÉ)

| Élément | Version / date (registre) | Pourquoi pas testé | Statut |
|---|---|---|---|
| Claude Code 2.1.340 — runner auto-hébergé : sessions sur le fournisseur cloud de `managed-settings.json` (changement cassant) ; `lockedEffortLevel` ; passerelle `managed.require_loaded_settings` | 2.1.340 / 2026-12-08 | demande une infra d'entreprise (runner, passerelle, réglages gérés) ; à lire avant toute mise à jour d'un runner auto-hébergé (sujets 1 et 3) | NON TESTÉ |
| Claude Agent SDK TS — passage à MCP SDK v2 (`@modelcontextprotocol/server` `^2.3.0`) annoncé | ≥ 7 jours après 0.3.340 (2026-12-08) | pas encore publié ; touche tout harnais qui utilise `createSdkMcpServer().instance` (sujet 1) | NON TESTÉ |
| pydantic-ai | 2.80.0 / 2026-12-09T01:14Z | notes non lues ; quota de 3 tests atteint | NON TESTÉ |
| OpenAI Codex CLI | 0.175.0 / 2026-12-09T02:00Z | concurrent (sujet 5) ; notes non lues | NON TESTÉ |
| langsmith | 0.16.10 / 2026-12-08T10:15Z | observabilité (sujet 3) ; notes non lues | NON TESTÉ |

## Limites

- **Pas de GPU** : aucun test de performance ; le sujet 7 (inférence) n'a rien donné de testable ce run.
- **Pas de vraie API** : Claude Code et le SDK TS ne parlent qu'à un faux endpoint local. Le comportement du vrai modèle face au refus de `mv` (nouvelle tentative, contournement par `cp` + `rm`) n'est pas testé.
- **Claude Code** : `/status` (interactif) et l'avertissement de transcript non enregistré : NON VÉRIFIÉ, condition de déclenchement non trouvée. Le reste du très long CHANGELOG 2.1.340 n'est pas testé.
- **SDK TS** : `CLAUDE_CODE_ENABLE_BG_SHELL_PRESSURE_REAP` non testé (pression mémoire non simulée).
- **LangGraph** : `stream_mode="messages"` et `stream_events(version="v3")` ne sont pas exercés dans le test de blocage ; `astream` n'est pas testé (la PR le dit non affecté).
- **Accès** : l'API GitHub est refusée pour les dépôts LangGraph et pydantic-ai dans cette session. Les notes des PR LangGraph ont été lues via un outil de résumé, sans le texte exact.

## Sources

- https://github.com/anthropics/claude-code/blob/main/CHANGELOG.md — 2.1.340, npm 2026-12-08T20:08:00Z
- https://www.npmjs.com/package/@anthropic-ai/claude-code/v/2.1.340 — 2026-12-08
- https://github.com/anthropics/claude-agent-sdk-typescript/blob/main/CHANGELOG.md — 0.3.340, npm 2026-12-08T20:09:49Z
- https://www.npmjs.com/package/@anthropic-ai/claude-agent-sdk/v/0.3.340 — 2026-12-08
- https://github.com/langchain-ai/langgraph/releases/tag/1.3.0 — 2026-12-08 22:33 UTC
- https://pypi.org/project/langgraph/1.3.0/ — 2026-12-08T22:33:03Z
- https://github.com/langchain-ai/langgraph/pull/10018 — fusionnée le 2026-12-04 (selon la page)
- https://github.com/langchain-ai/langgraph/pull/9991 — fusionnée le 2026-12-02 (selon la page)
- https://pypi.org/project/pydantic-ai/2.80.0/ — 2026-12-09
- https://www.npmjs.com/package/@openai/codex/v/0.175.0 — 2026-12-09
- https://pypi.org/project/langsmith/0.16.10/ — 2026-12-08
- https://github.com/NousResearch/hermes-agent (tags, dernier v0.23.6) — vérifié le 2026-12-09
