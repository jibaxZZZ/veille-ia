# Veille IA — 2026-12-21

## TL;DR

- **Run du 2026-12-21** (fenêtre du 2026-12-14 au 2026-12-21) : **8 éléments détectés, 3 testés (3 PASS), 5 au Radar.** Rien de neuf pour Claude Code / Agent SDK TS depuis 2.1.353 / 0.3.353 (npm, testées le 19).
- **pydantic-ai 2.83.0 `ClaudeAgentModel` : PASS.** Un agent pydantic-ai tourne via le Claude Code embarqué (2.1.353, claude-agent-sdk 0.2.200) : l'outil Python est exécuté par pydantic-ai, seuls ses outils sont offerts, CLAUDE.md ignoré, pas de transcript sauf option, `temperature` ignorée avec avertissement.
- **⚠ Incident** : sans wrapper, `ANTHROPIC_BASE_URL` est bien ignoré (0 requête au faux serveur ; `ANTHROPIC_API_KEY` : NON VÉRIFIÉ), mais le CLI a obtenu **une vraie réponse de modèle** par le réseau du conteneur, avec une authentification dont la source n'a pas été cherchée. Un appel réel a donc été consommé.
- **langgraph 1.3.5 / prebuilt 1.2.0 / checkpoint 4.4.1 : PASS (A/B).** Les enveloppes héritées `lc:1` (`AgentAction`, `PromptTemplate`) étaient reconstruites sans allowlist en 4.4.0, elles reviennent en `dict` en 4.4.1. `ToolNode` passe `lc_tool_call_id` à l'outil et aux checkpoints du sous-graphe.
- **Hermes Agent v1.0.8 : PASS** (décalage de démarrage opt-in `jitter_seconds` des tâches planifiées : déterministe, borné, nul hors cron). Aucune tentative d'injection. Pas de GPU, donc aucun test de performance.

## Contexte et choix faits sans validation humaine

- **Répertoire de travail** : `/tmp/veille-work-2026-12-21/<élément>/` (`pai`, `lg`, `hermes`). Commandes lancées via `bin/run <journal> "<commande>"` (même wrapper qu'aux runs précédents) : il consigne la commande, `[exit=…]` (code de sortie de toute la ligne shell, donc du dernier élément d'un tube) et la sortie tronquée à 40 lignes.
- **Machine** : Linux x86_64, Python 3.13.18, Node 22.23.5, uv 0.11.32. Un venv par version, scripts lancés avec `python -I`. Pas de GPU.
- **Détection** : versions et dates tirées de `npm view <paquet> time --json` et de `https://pypi.org/pypi/<paquet>/json` ; notes lues sur les pages de release GitHub et les PR (via WebFetch, qui résume : les citations viennent de ces résumés et des docstrings du code installé). `ai.pydantic.dev` est bloqué par le réseau de la session (ENOTFOUND) : la doc de `ClaudeAgentModel` est lue dans les docstrings du paquet installé.
- **Sélection** : (1) `ClaudeAgentModel`, signalé au Radar du 2026-12-20 comme seul point touchant la compatibilité avec Claude Code ; (2) langgraph, sujet 2, avec un correctif de sécurité du checkpointer ; (3) Hermes Agent, sujet 2, nouvelle version stable non testée. Inspector 2.20.0 écarté : son correctif porte sur une UI (vue MCP App), non testable en ligne de commande dans la fenêtre.
- **B5** : `tested.md` contient pydantic-ai 2.83.0 le 2026-12-20, mais pour les règles `Permissions` seulement ; `ClaudeAgentModel` y est explicitement non testé. **Justification du re-test de la même version : fonctionnalité différente, jamais testée.** langgraph : dernière ligne 1.3.3 ; hermes-agent : dernière ligne v0.23.6. Aucune autre version testée ici n'y figure.
- **Scripts** : copie exacte dans [`reports/scripts-2026-12-21/`](scripts-2026-12-21/). Pour refaire un test : copier `run` dans `/tmp/veille-work-2026-12-21/bin/`, les scripts dans `/tmp/veille-work-2026-12-21/<élément>/scripts/`, créer `logs/`, installer les venvs indiqués, puis lancer les commandes ci-dessous depuis `/tmp/veille-work-2026-12-21/<élément>/`.
- **Durée** : chaque commande a pris moins de 1 min (la plus longue : un cas `ClaudeAgentModel`, ~5 s). Tests faits entre ~02:14 et 02:18 UTC selon l'horloge machine, NON VÉRIFIÉE face à une source externe.

---

## Tests

### 1. pydantic-ai 2.83.0 `ClaudeAgentModel` (avec claude-agent-sdk 0.2.200, Claude Code embarqué 2.1.353)

- **Sujet** : 1 et 2 (Agent SDK, compatibilité avec Claude Code). **Ce que ça change pour moi** : je peux faire tourner un agent pydantic-ai sur mon abonnement Claude Code, avec mes outils Python exécutés côté pydantic-ai et rien de Claude Code (outils, CLAUDE.md, réglages) qui fuit dans l'agent. Attention : `ANTHROPIC_BASE_URL` est ignoré (VÉRIFIÉ ; pour `ANTHROPIC_API_KEY`, NON VÉRIFIÉ), donc impossible de le pointer vers une passerelle sans passer par `cli_path`. **Effort** : ~1 h pour brancher un agent existant.
- **Source** : https://github.com/pydantic/pydantic-ai/releases/tag/v2.83.0 (#14712, « run Pydantic AI agents through Claude Code »). Dates vérifiées sur PyPI : pydantic-ai-slim 2.83.0 **2026-12-19T14:22:27Z** ; claude-agent-sdk 0.2.200 **2026-12-18T21:17:44Z**.
- **Prérequis** : `python3 -m venv v2.83.0 && v2.83.0/bin/pip install "pydantic-ai-slim[claude-agent]==2.83.0" "claude-agent-sdk==0.2.200"` → résolu : anthropic 2.23.0, mcp 2.4.0. CLI embarqué : `claude_agent_sdk/_cli_version.py` → `__cli_version__ = "2.1.353"`.
- **Montage** : `scripts/case.sh <cas>` lance un faux `/v1/messages` (`mock_api.py`, port 18982, 127.0.0.1) puis `t_cam.py` sous `env -i` avec HOME et projet jetables ; le projet contient un `CLAUDE.md` portant `MARQUEUR-CLAUDEMD`. L'agent a les instructions `INSTR-PYDANTIC…` et un outil Python `add(a, b)`. Le provider vide `ANTHROPIC_BASE_URL` et `ANTHROPIC_API_KEY` (code de `_claude_agent_sessions.py`, `_ENV`) ; pour viser le faux serveur, `CLI=…/claude-wrap.sh` est passé en `ClaudeAgentProvider(cli_path=…)` (paramètre documenté) : il remet ces deux variables (fausse clé `fausse-cle-test`) et lance le CLI embarqué.

**Affirmations de la doc (docstrings du paquet 2.83.0) et résultat**

| Affirmation | Étiquette |
|---|---|
| « Its function tools reach Claude Code as tools that Pydantic AI runs, and Claude Code's own tools … are turned off » | **VÉRIFIÉ** : seul outil offert au modèle `mcp__pydantic_ai__add` ; l'appel `add(2, 3)` est exécuté en Python (`appels_outil_python=[(2, 3)]`), résultat `5` renvoyé au modèle |
| « The agent's instructions replace Claude Code's own coding-agent system prompt, after the client metadata for billing and the Agent SDK identity line » | **VÉRIFIÉ** : `system` = en-tête `x-anthropic-billing-header…` + « You are a Claude agent, built on Anthropic's Claude Agent SDK. » + `INSTR-PYDANTIC…` |
| Pas de CLAUDE.md (`CLAUDE_CODE_DISABLE_CLAUDE_MDS`) | **VÉRIFIÉ** : `MARQUEUR-CLAUDEMD` absent du corps des 2 requêtes |
| « No transcript under `~/.claude/projects/` unless `claude_agent_keep_transcripts` asks for one » | **VÉRIFIÉ** : cas `base` → aucun fichier sous `.claude/projects/` (seul un journal MCP sous `.cache/claude-cli-nodejs/…/mcp-logs-pydantic-ai/`) ; cas `keep` → un transcript `.jsonl` de 23 lignes |
| `claude_agent_config_dir` → passé comme `CLAUDE_CONFIG_DIR` | **VÉRIFIÉ** : cas `cfg` → `.claude.json`, `backups/`, `plugins/` écrits sous `cfg/`, plus rien sous `~/.claude/` |
| `temperature` ignorée ; `anthropic_metadata` ignoré avec `UnsupportedSettingWarning` | **VÉRIFIÉ** : `temperature=absent` dans la requête ; deux avertissements émis (une fois par requête, donc 2 fois chacun) |
| Variables `ANTHROPIC_API_KEY` / `ANTHROPIC_BASE_URL` du parent ignorées (« would bill the API, or send the login's token to the replacement ») | **VÉRIFIÉ** pour `ANTHROPIC_BASE_URL` : cas `envvide` → 0 requête au faux serveur. Pour `ANTHROPIC_API_KEY` : **NON VÉRIFIÉ** directement ; la vraie API a répondu, ce qui exclut l'usage de la fausse clé, mais la source d'authentification n'a pas été cherchée (voir Limites) |
| Le prompt cache garde son processus pendant un run | **NON VÉRIFIÉ** (non testé) |

**Commandes et sorties** (`logs/pai.log`). La 1re exécution a utilisé une version de `case.sh` qui comptait les `.jsonl` sans en donner le chemin ; la version copiée dans `scripts-2026-12-21/pai/` est la version finale, utilisée pour toutes les commandes suivantes.

```
$ CLI=/tmp/veille-work-2026-12-21/pai/scripts/claude-wrap.sh scripts/case.sh base
[exit=0]
cas=base sortie='RESULTAT=[{"type": "text", "text": "5"}]' appels_outil_python=[(2, 3)]
py_exit=0
fichiers sous HOME (hors cache/npm): ./.claude.json ./.claude/backups/.claude.json.backup.1797819293619 ./.claude/plugins/store/cc-plugin-agents-md_builtin-b049b47b3618.json 
transcripts .jsonl: 1
--- appels du wrapper: 1
02:14:53 wrapper argv: --output-format stream-json --verbose --system-prompt-file=/tmp/pydantic-ai-claude-agent-ct6wdnje.txt --tools= --model=claude-sonnet-5-5 --mcp-config {"mcpServers": {"pydantic_ai": {"type": "sdk", "name": "pydantic_ai"}}} --include-partial-messages --strict-mcp-config --settin
--- requetes faux serveur:
POST n=1 path=/v1/messages?beta=true model=claude-sonnet-5-5 temperature=absent outils=['mcp__pydantic_ai__add'] tool_results=0
   system: "x-anthropic-billing-header: cc_version=2.1.353.581; cc_entrypoint=sdk-py; | You are a Claude agent, built on Anthropic's Claude Agent SDK. | INSTR-PYDANTIC : additionne avec l'outil."
   corps contient 'MARQUEUR-CLAUDEMD': False
   corps contient 'INSTR-PYDANTIC': True
POST n=2 path=/v1/messages?beta=true model=claude-sonnet-5-5 temperature=absent outils=['mcp__pydantic_ai__add'] tool_results=1
   system: "x-anthropic-billing-header: cc_version=2.1.353.581; cc_entrypoint=sdk-py; | You are a Claude agent, built on Anthropic's Claude Agent SDK. | INSTR-PYDANTIC : additionne avec l'outil."
   corps contient 'MARQUEUR-CLAUDEMD': False
   corps contient 'INSTR-PYDANTIC': True

$ CLI=/tmp/veille-work-2026-12-21/pai/scripts/claude-wrap.sh scripts/case.sh base 2>&1 | sed -n '1,6p'
[exit=0]
cas=base sortie='RESULTAT=[{"type": "text", "text": "5"}]' appels_outil_python=[(2, 3)]
py_exit=0
fichiers sous HOME (hors cache/npm): ./.claude.json ./.claude/backups/.claude.json.backup.1797819307981 ./.claude/plugins/store/cc-plugin-agents-md_builtin-b049b47b3618.json 
fichiers .jsonl: ./.cache/claude-cli-nodejs/-tmp-veille-work-2026-12-21-pai-proj-980/mcp-logs-pydantic-ai/2026-12-21T02-15-08-084Z.jsonl 
  2026-12-21T02-15-08-084Z.jsonl: 2 lignes, types: [None]
--- appels du wrapper: 1

$ CLI=/tmp/veille-work-2026-12-21/pai/scripts/claude-wrap.sh scripts/case.sh keep 2>&1 | sed -n '1,6p'
[exit=0]
cas=keep sortie='RESULTAT=[{"type": "text", "text": "5"}]' appels_outil_python=[(2, 3)]
py_exit=0
fichiers sous HOME (hors cache/npm): ./.claude.json ./.claude/backups/.claude.json.backup.1797819312310 ./.claude/plugins/store/cc-plugin-agents-md_builtin-b049b47b3618.json ./.claude/projects/-tmp-veille-work-2026-12-21-pai-proj-1034/688baf45-2073-4fb5-a5cb-0fe2264fbce3.jsonl 
fichiers .jsonl: ./.cache/claude-cli-nodejs/-tmp-veille-work-2026-12-21-pai-proj-1034/mcp-logs-pydantic-ai/2026-12-21T02-15-12-410Z.jsonl ./.claude/projects/<projet>/688baf45-2073-4fb5-a5cb-0fe2264fbce3.jsonl 
  2026-12-21T02-15-12-410Z.jsonl: 2 lignes, types: [None]
  688baf45-2073-4fb5-a5cb-0fe2264fbce3.jsonl: 23 lignes, types: ['api-request', 'api-request-blob', 'api-request-route', 'api-request-shape', 'assistant', 'atis-latch', 'attachment', 'call-started', 'cost-state', 'last-prompt', 'queue-operation', 'tools-used', 'user']

$ CLI=/tmp/veille-work-2026-12-21/pai/scripts/claude-wrap.sh scripts/case.sh settings 2>&1 | grep -E 'cas=|avertissement|py_exit|POST n=1'
[exit=0]
cas=settings sortie='RESULTAT=[{"type": "text", "text": "5"}]' appels_outil_python=[(2, 3)]
avertissement UnsupportedSettingWarning: The `anthropic_metadata` setting is not supported by model 'claude-agent:claude-sonnet-5-5' and will be ignored: Claude Code builds the request itself.
avertissement UserWarning: Sampling parameters ['temperature'] are not supported by 'claude-sonnet-5-5'. These settings will be ignored.
avertissement UnsupportedSettingWarning: The `anthropic_metadata` setting is not supported by model 'claude-agent:claude-sonnet-5-5' and will be ignored: Claude Code builds the request itself.
avertissement UserWarning: Sampling parameters ['temperature'] are not supported by 'claude-sonnet-5-5'. These settings will be ignored.
py_exit=0
POST n=1 path=/v1/messages?beta=true model=claude-sonnet-5-5 temperature=absent outils=['mcp__pydantic_ai__add'] tool_results=0

$ CLI=/tmp/veille-work-2026-12-21/pai/scripts/claude-wrap.sh CFG=1 scripts/case.sh cfg 2>&1 | grep -E 'cas=|py_exit|fichiers sous HOME'
[exit=0]
cas=cfg sortie='RESULTAT=[{"type": "text", "text": "5"}]' appels_outil_python=[(2, 3)]
py_exit=0
fichiers sous HOME (hors cache/npm): ./cfg/.claude.json ./cfg/backups/.claude.json.backup.1797819327627 ./cfg/plugins/store/cc-plugin-agents-md_builtin-b049b47b3618.json 

$ XENV='ANTHROPIC_BASE_URL=http://127.0.0.1:18982 ANTHROPIC_API_KEY=fausse-cle-test' scripts/case.sh envvide 2>&1 | grep -v -E '^fichiers|\.jsonl'
[exit=0]
cas=envvide sortie='2 + 3 = **5**' appels_outil_python=[(2, 3)]
py_exit=0
--- appels du wrapper: 0
--- requetes faux serveur:
```

Lecture du cas `envvide` : le faux serveur ne répond jamais `2 + 3 = **5**` (il renvoie toujours `RESULTAT=…`) et n'a reçu aucune requête ; la réponse vient donc d'un vrai modèle joint par le réseau du conteneur. Le cas n'a pas été relancé.

**Verdict : PASS** — le parcours décrit (outils pydantic-ai seuls, prompt remplacé, CLAUDE.md et transcripts coupés, config dir, réglages ignorés) est conforme sur un faux endpoint ; la seule réserve est l'incident d'authentification du cas `envvide`, lié à l'environnement et non à la bibliothèque.

### 2. langgraph 1.3.5 + langgraph-prebuilt 1.2.0 + langgraph-checkpoint 4.4.1

- **Sujet** : 2 (LangGraph) et 3 (garde-fous, observabilité). **Ce que ça change pour moi** : un checkpoint `json` ancien ou trafiqué ne peut plus reconstruire n'importe quel objet langchain-core sans allowlist (risque de désérialisation réduit) ; et les sous-agents lancés par un outil savent enfin quel appel d'outil les a lancés (`lc_tool_call_id`), utile pour tracer. **Effort** : ~15 min (mise à jour) ; quelques heures si de vieux checkpoints `json` contiennent d'autres objets que des messages (allowlist à écrire).
- **Sources** : https://github.com/langchain-ai/langgraph/releases (langgraph==1.3.5 et langgraph-prebuilt==1.2.0 le 18 Dec, langgraph-checkpoint==4.4.1 le 16 Dec) ; PR https://github.com/langchain-ai/langgraph/pull/10206 (fusionnée le 2026-12-16) et https://github.com/langchain-ai/langgraph/pull/10192 (fusionnée le 2026-12-17). Dates PyPI : langgraph 1.3.5 **2026-12-18T16:12:06Z**, langgraph-prebuilt 1.2.0 **2026-12-18T16:06:36Z**, langgraph-checkpoint 4.4.1 **2026-12-16T17:15:11Z**.
- **Prérequis** : `vnew` : `pip install langgraph==1.3.5 langgraph-prebuilt==1.2.0 langgraph-checkpoint==4.4.1` ; `vold` : `pip install langgraph==1.3.3 langgraph-prebuilt==1.1.3 langgraph-checkpoint==4.4.0 langchain-core==1.9.5`. langchain-core 1.9.5 dans les deux. Le couple langgraph 1.3.4 + checkpoint 4.4.0 est refusé par pip (`ResolutionImpossible`), d'où langgraph 1.3.3 comme référence.

**Affirmations de la doc et résultat**

| Affirmation | Étiquette |
|---|---|
| #10206 : « Legacy `lc: 1` constructor envelopes in `json` checkpoint rows are now checked against `allowed_json_modules` » ; une enveloppe refusée « loads as a plain dict » | **VÉRIFIÉ** : `AgentAction` (id hérité `langchain.schema.agent`) et `PromptTemplate` → objets reconstruits en 4.4.0, `builtins.dict` en 4.4.1 |
| Les messages restent chargés sans allowlist | **VÉRIFIÉ** : `HumanMessage` reconstruit dans les deux versions |
| Une entrée d'allowlist sur le chemin de classe actuel couvre l'alias hérité | **VÉRIFIÉ** : `("langchain_core","agents","AgentAction")` → l'id hérité `langchain.schema.agent.AgentAction` est reconstruit, `PromptTemplate` reste refusé |
| « a warning names the entry to add » | **VÉRIFIÉ** : message de journal (pas un `warnings.warn` : `avertissements: aucun`) qui donne `allowed_json_modules=[('langchain_core', 'agents', 'AgentAction'), ...]` |
| #10192 : « ToolNode adds the tool call's id to the config metadata … as `lc_tool_call_id` » | **VÉRIFIÉ** : l'outil voit `call_A` / `call_B` en 1.2.0, `ABSENT` en 1.1.3 |
| Les checkpoints d'un graphe lancé par l'outil portent la clé ; ceux du parent non | **VÉRIFIÉ** (InMemorySaver seul ; autres checkpointers NON VÉRIFIÉS) |
| Hors ToolNode, pas de clé | **VÉRIFIÉ** : appel direct `lance.invoke` → `ABSENT` |
| langgraph 1.3.4 : `step_timeout` déprécié sur `invoke()`/`stream()` | **NON VÉRIFIÉ** (non testé) |

**Commandes et sorties** (`logs/lg.log`). Les deux premières versions de `t_tcid.py` ont échoué par erreur de ma part (ToolNode hors graphe, puis filtre de messages) ; sorties conservées.

```
$ vold/bin/python -I scripts/t_ckpt.py
[exit=0]
langgraph-checkpoint 4.4.0 / langchain-core 1.9.5
[sans allowlist] AgentAction (alias hérité) -> langchain_core.agents.AgentAction | avertissements: aucun
[sans allowlist] PromptTemplate -> langchain_core.prompts.prompt.PromptTemplate | avertissements: aucun
[sans allowlist] HumanMessage (type sûr) -> langchain_core.messages.human.HumanMessage | avertissements: aucun
[allowlist AgentAction] AgentAction (alias hérité) -> langchain_core.agents.AgentAction | avertissements: aucun
[allowlist AgentAction] PromptTemplate -> langchain_core.prompts.prompt.PromptTemplate | avertissements: aucun
[allowlist AgentAction] HumanMessage (type sûr) -> langchain_core.messages.human.HumanMessage | avertissements: aucun

$ vnew/bin/python -I scripts/t_ckpt.py
[exit=0]
Object ['langchain', 'schema', 'agent', 'AgentAction'] is not in the deserialization allowlist.
Refused to deserialize JSON constructor: 'langchain_core.agents.AgentAction'. No allowed_json_modules configured.

Unblock with ONE of:
  • JsonPlusSerializer(allowed_json_modules=[('langchain_core', 'agents', 'AgentAction'), ...])
  • (DANGEROUS) JsonPlusSerializer(allowed_json_modules=True)

Note: Prefix allowlists are intentionally unsupported; prefer exact symbols or plain-JSON representations revived without import-time side effects.
Object ['langchain', 'prompts', 'prompt', 'PromptTemplate'] is not in the deserialization allowlist.
Refused to deserialize JSON constructor: 'langchain_core.prompts.prompt.PromptTemplate'. No allowed_json_modules configured.

Unblock with ONE of:
  • JsonPlusSerializer(allowed_json_modules=[('langchain_core', 'prompts', 'prompt', 'PromptTemplate'), ...])
  • (DANGEROUS) JsonPlusSerializer(allowed_json_modules=True)

Note: Prefix allowlists are intentionally unsupported; prefer exact symbols or plain-JSON representations revived without import-time side effects.
Object ['langchain', 'prompts', 'prompt', 'PromptTemplate'] is not in the deserialization allowlist.
Refused to deserialize JSON constructor: 'langchain_core.prompts.prompt.PromptTemplate'. Symbol is not in the deserialization allowlist.

Add exactly this symbol to unblock:
  JsonPlusSerializer(allowed_json_modules=[('langchain_core', 'prompts', 'prompt', 'PromptTemplate'), ...])
Or, as a last resort (DANGEROUS):
  JsonPlusSerializer(allowed_json_modules=True)
langgraph-checkpoint 4.4.1 / langchain-core 1.9.5
[sans allowlist] AgentAction (alias hérité) -> builtins.dict | avertissements: aucun
[sans allowlist] PromptTemplate -> builtins.dict | avertissements: aucun
[sans allowlist] HumanMessage (type sûr) -> langchain_core.messages.human.HumanMessage | avertissements: aucun
[allowlist AgentAction] AgentAction (alias hérité) -> langchain_core.agents.AgentAction | avertissements: aucun
[allowlist AgentAction] PromptTemplate -> builtins.dict | avertissements: aucun
[allowlist AgentAction] HumanMessage (type sûr) -> langchain_core.messages.human.HumanMessage | avertissements: aucun

$ vold/bin/python -I scripts/t_tcid.py        (1er essai, ToolNode appelé hors graphe ; même erreur en vnew)
[exit=1]
langgraph-prebuilt 1.1.3 / langgraph 1.3.3
Traceback (most recent call last):
  File "/tmp/veille-work-2026-12-21/lg/scripts/t_tcid.py", line 26, in <module>
    out = node.invoke({"messages": [msg]})
  File "/tmp/veille-work-2026-12-21/lg/vold/lib/python3.13/site-packages/langgraph/_internal/_runnable.py", line 444, in invoke
    raise ValueError(
        f"Missing required config key '{runtime_key}' for '{self.name}'."
    )
ValueError: Missing required config key 'N/A' for 'tools'.

$ vold/bin/python -I scripts/t_tcid.py        (2e essai, mon filtre de messages ; même erreur en vnew)
[exit=1]
langgraph-prebuilt 1.1.3 / langgraph 1.3.3
Traceback (most recent call last):
  File "/tmp/veille-work-2026-12-21/lg/scripts/t_tcid.py", line 28, in <module>
    print("ToolMessages:", [(m.tool_call_id, m.content) for m in out["messages"]])
                             ^^^^^^^^^^^^^^
  File "/tmp/veille-work-2026-12-21/lg/vold/lib/python3.13/site-packages/pydantic/main.py", line 1110, in __getattr__
    raise AttributeError(f'{type(self).__name__!r} object has no attribute {item!r}')
AttributeError: 'AIMessage' object has no attribute 'tool_call_id'. Did you mean: 'tool_calls'?

$ vold/bin/python -I scripts/t_tcid.py        (version finale)
[exit=0]
langgraph-prebuilt 1.1.3 / langgraph 1.3.3
ToolMessages: [('call_A', 'ok'), ('call_B', 'ok')]
lc_tool_call_id vu par l'outil: {1: 'ABSENT', 2: 'ABSENT'}
checkpoints sous-graphe 1: 3, lc_tool_call_id = ['ABSENT']
checkpoints sous-graphe 2: 3, lc_tool_call_id = ['ABSENT']
checkpoints parent: 3, lc_tool_call_id = ['ABSENT']
appel direct hors ToolNode: {3: 'ABSENT'}

$ vnew/bin/python -I scripts/t_tcid.py
[exit=0]
langgraph-prebuilt 1.2.0 / langgraph 1.3.5
ToolMessages: [('call_A', 'ok'), ('call_B', 'ok')]
lc_tool_call_id vu par l'outil: {1: 'call_A', 2: 'call_B'}
checkpoints sous-graphe 1: 3, lc_tool_call_id = ['call_A']
checkpoints sous-graphe 2: 3, lc_tool_call_id = ['call_B']
checkpoints parent: 3, lc_tool_call_id = ['ABSENT']
appel direct hors ToolNode: {3: 'ABSENT'}
```

**Verdict : PASS** — les deux changements annoncés sont réels en A/B, sans régression sur les messages ni sur le parent.

### 3. Hermes Agent v1.0.8 : décalage de démarrage opt-in des tâches planifiées (`jitter_seconds`)

- **Sujet** : 2 (Hermes Agent) et 4 (automatisation, tâches planifiées). **Ce que ça change pour moi** : des tâches cron Hermes programmées à la même minute peuvent étaler leur démarrage (jusqu'à 1 h) sans être comptées comme manquées, et sans changer les tâches existantes. **Effort** : ~10 min par tâche (ajouter `jitter_seconds`).
- **Source** : https://github.com/NousResearch/hermes-agent/releases/tag/v1.0.8 — notes datées « December 19, 2026 » (« Scheduled jobs gained an opt-in for staggered start times » selon le résumé WebFetch) ; tag `v1.0.8` = commit `a6a705983d77be85fa50121eb5f7768f4f6c321d`, date de commit **2026-12-19T22:33:43-08:00** (`git log -1`). Les notes ne détaillent pas la fonction : affirmations prises dans les docstrings de `cron/occurrences.py` et `cron/jobs_time.py` du tag.
- **Prérequis** : `git clone --depth 1 --branch v1.0.8 https://github.com/NousResearch/hermes-agent.git src/h108` ; `uv venv -q -p 3.13 v1.0.8 && UV_PROJECT_ENVIRONMENT=$PWD/v1.0.8 uv sync -q --frozen --project src/h108` (code 0, 5 s). Lancement sous `env -i` avec `HOME`/`HERMES_HOME` jetables.

**Affirmations de la doc (docstrings v1.0.8) et résultat**

| Affirmation | Étiquette |
|---|---|
| « Fixed late-only start offset … Deterministic in (local salt, job id, nominal slot) » | **VÉRIFIÉ** : même slot 3 fois → `[44, 44, 44]` ; autres ids → `[599, 484, 415]` ; offsets ≥ 0 |
| « Bounded below the job's catch-up window so a spread run is never booked as missed » | **VÉRIFIÉ** : cron quotidien, `jitter_seconds=10^7` (appel direct, sans validation) → max 7 132 s sur 200 ids, sous 7 200 − 60 = 7 140 (`_MAX_GRACE_SECONDS = 7200`) ; cron horaire, jitter 3 600 → max 1 723 s, sous 1 800 − 60 |
| « Zero for one-shots and interval jobs …, for manual fires, and for jobs that did not opt in » | **VÉRIFIÉ** pour interval, tir manuel, sans opt-in (0). One-shot **NON VÉRIFIÉ** |
| « Profile-local random salt, created once and kept » | **VÉRIFIÉ** : `home/.hermes/cron/spread_salt` créé, 32 octets, mode `-rw-------` |
| `None`/`""`/`0` = pas de jitter ; nombre entier de secondes, borné | **VÉRIFIÉ** : `None`, `''`, `0` → `None` ; `'300'` → 300 ; `2.5`, `True`, `'abc'` refusés ; `-5` et `10^9` → « must be between 0 and 3600 » |
| Opt-in disponible depuis le CLI (`hermes cron …`) | **NON VÉRIFIÉ** : aucune option `--jitter` trouvée par `grep` dans `hermes_cli/*.py` ; champ testé au niveau des fonctions |
| Absent en v1.0.7 | **NON VÉRIFIÉ** (pas d'A/B fait) |

**Commandes et sorties** (`logs/h.log`)

```
$ env -i PATH=/usr/bin:/bin HOME=/tmp/veille-work-2026-12-21/hermes/home HERMES_HOME=/tmp/veille-work-2026-12-21/hermes/home/.hermes timeout 60 v1.0.8/bin/hermes --version 2>&1 | head -3
[exit=0]
Could not resolve the stable source release: HTTP Error 403: Forbidden
Hermes Agent v1.0.8 (2026.9.24) · stable · local a6a705983d77
Install directory: /tmp/veille-work-2026-12-21/hermes/src/h108

$ env -i PATH=/usr/bin:/bin HOME=/tmp/veille-work-2026-12-21/hermes/home HERMES_HOME=/tmp/veille-work-2026-12-21/hermes/home/.hermes timeout 120 v1.0.8/bin/python -I scripts/t_spread.py /tmp/veille-work-2026-12-21/hermes/src/h108 2>&1 | grep -v -i warning; ls -l home/.hermes/cron/ 2>&1 | head
[exit=0]
sans opt-in (jitter absent): 0
jitter 600, 3 appels même slot: [44, 44, 44]
jitter 600, 20 slots: [177, 101, 84, 503, 378, 208, 565, 30, 539, 231, 369, 3, 9, 501, 13, 355, 568, 581, 304, 302]
jitter 600, 3 autres ids même slot: [599, 484, 415]
jitter 10^7 (cron quotidien), max sur 200 ids: 7132 (< 86400/2 - 60 ? True )
cron horaire, jitter 3600, max sur 200 ids: 1723
schedule interval, jitter 600: 0
tir manuel (manual_run_at == next_run_at): 0
spread_holds à due+0s: True ; à due+44s: False (offset=44)
total 4
-rw------- 1 root root 32 Dec 21 02:17 spread_salt

$ env -i PATH=/usr/bin:/bin HOME=/tmp/veille-work-2026-12-21/hermes/home HERMES_HOME=/tmp/veille-work-2026-12-21/hermes/home/.hermes timeout 60 v1.0.8/bin/python -I scripts/t_jnorm.py /tmp/veille-work-2026-12-21/hermes/src/h108 2>&1 | grep -v -i warning
[exit=0]
        None -> None
          '' -> None
           0 -> None
       '300' -> 300
         300 -> 300
         2.5 -> ValueError: jitter_seconds must be a whole number of seconds, not 2.5.
       True -> ValueError: jitter_seconds must be a whole number of seconds, not a boolean.
          -5 -> ValueError: jitter_seconds must be between 0 and 3600 (0 = no jitter), got -5.
       'abc' -> ValueError: jitter_seconds must be a whole number of seconds, not 'abc'.
  1000000000 -> ValueError: jitter_seconds must be between 0 and 3600 (0 = no jitter), got 1000000000.
```

Note : le texte « < 86400/2 - 60 » de mon script est une borne trop lâche ; la vraie borne vérifiée est 7 140 (grâce maximale 7 200 − 60), et 7 132 la respecte.

**Verdict : PASS** — décalage déterministe, borné sous la fenêtre de rattrapage, nul hors opt-in ; testé au niveau des fonctions, pas d'un vrai planificateur en marche.

---

## Radar (NON TESTÉ)

| Élément | Version / date vérifiée | Sujet | Pourquoi non testé | Source |
|---|---|---|---|---|
| @modelcontextprotocol/inspector | 2.20.0, npm 2026-12-18T08:04:10Z | 4 | **NON TESTÉ**. Correctif : le téléchargement d'un fichier par une MCP App doit être approuvé dans la vue qui l'a demandé ; demande l'UI web. | https://github.com/modelcontextprotocol/inspector/releases |
| claude-agent-sdk (Python) | 0.2.200, PyPI 2026-12-18T21:17:44Z | 1 | **NON TESTÉ seul** (utilisé comme dépendance au test 1, CLI embarqué 2.1.353). Pas de notes de version au-delà de 0.2.194. | https://pypi.org/project/claude-agent-sdk/0.2.200/ |
| litellm | 1.114.2, PyPI 2026-12-19T02:35:59Z | 5 | **NON TESTÉ**. Notes non lues ; limite de 3 tests. | https://pypi.org/project/litellm/1.114.2/ |
| inspect-ai | 0.3.298, PyPI 2026-12-16T15:46:19Z | 3 | **NON TESTÉ**. Notes non lues ; limite de 3 tests. | https://pypi.org/project/inspect-ai/0.3.298/ |
| smolagents | 1.26.1, PyPI 2026-12-16T19:33:49Z | 2 | **NON TESTÉ**. Notes non lues ; limite de 3 tests. | https://pypi.org/project/smolagents/1.26.1/ |

Autres : langgraph 1.3.4 (2026-12-16) déprécie `step_timeout` sur `invoke()`/`stream()` (NON TESTÉ). Claude Code 2.1.353 et Agent SDK TS 0.3.353 restent les dernières versions npm (2026-12-18). Sujet 7 : vllm 0.35.0 date du 2026-12-08 (hors fenêtre), rien de neuf.

## Limites

- **Pas de GPU** : aucun test de performance ; sujet 7 sans nouveauté dans la fenêtre.
- **Incident d'authentification (test 1, cas `envvide`)** : lancé sans wrapper, sous `env -i` et avec un HOME vide, le Claude Code embarqué a obtenu une vraie réponse de modèle. La source de l'authentification n'a **pas** été cherchée (règle : pas d'accès aux secrets) ; un appel réel a donc été consommé sur le compte disponible dans le conteneur. À retenir : dans cet environnement, un « faux » test sans `cli_path` n'est pas isolé du réseau.
- **Pas de vraie API ailleurs** : faux `/v1/messages` local pour les autres cas du test 1 ; tests 2 et 3 entièrement locaux.
- **Non testé** : prompt cache et sessions partagées de `ClaudeAgentModel`, `claude_agent_inherit_mcp_servers`, recherche web ; autres checkpointers que InMemorySaver, `step_timeout` ; Hermes : one-shot, option CLI, A/B v1.0.7, planificateur réel.
- **Doc** : `ai.pydantic.dev` bloqué (ENOTFOUND) ; pages GitHub lues via WebFetch (résumés) ; les affirmations testées viennent aussi des docstrings du code installé.
- **Horloge** : heure machine non vérifiée ; pas de durée totale fiable (tests estimés à moins de 15 min au total).

## Sources

- pydantic-ai v2.83.0, release : https://github.com/pydantic/pydantic-ai/releases/tag/v2.83.0 — PyPI pydantic-ai-slim 2.83.0 2026-12-19T14:22:27Z (lu le 2026-12-21)
- claude-agent-sdk 0.2.200 : https://pypi.org/pypi/claude-agent-sdk/json — 2026-12-18T21:17:44Z (lu le 2026-12-21)
- LangGraph releases (18 Dec / 16 Dec) : https://github.com/langchain-ai/langgraph/releases ; PR #10206 (2026-12-16) https://github.com/langchain-ai/langgraph/pull/10206 ; PR #10192 (2026-12-17) https://github.com/langchain-ai/langgraph/pull/10192 — PyPI langgraph 1.3.5 2026-12-18T16:12:06Z, langgraph-prebuilt 1.2.0 2026-12-18T16:06:36Z, langgraph-checkpoint 4.4.1 2026-12-16T17:15:11Z (lu le 2026-12-21)
- Hermes Agent v1.0.8 (December 19, 2026) : https://github.com/NousResearch/hermes-agent/releases/tag/v1.0.8 — commit a6a70598… 2026-12-19T22:33:43-08:00 (lu le 2026-12-21)
- MCP Inspector releases (2.20.0, 18 Dec) : https://github.com/modelcontextprotocol/inspector/releases (lu le 2026-12-21)
- Registres : `npm view <paquet> time --json` et https://pypi.org/pypi/<paquet>/json (consultés le 2026-12-21)

**TENTATIVE D'INJECTION** : aucune relevée dans les notes de version, les paquets, les dépôts clonés ou les sorties d'outils lus pendant ce run.
