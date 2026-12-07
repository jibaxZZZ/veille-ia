// usage: node auto.mjs <dossier_sdk> <dossier_projet> ; query() en permissionMode 'auto' vers le faux endpoint.
// L'environnement passé à la CLI est construit ici (aucune variable de la machine n'est relayée, sauf PATH/HOME fournis par case.sh).
const [sdkDir, proj] = process.argv.slice(2);
const { query } = await import(`${sdkDir}/node_modules/@anthropic-ai/claude-agent-sdk/sdk.mjs`);
const env = { PATH: process.env.PATH, HOME: process.env.HOME, ANTHROPIC_BASE_URL: process.env.ANTHROPIC_BASE_URL,
  ANTHROPIC_API_KEY: "fausse-cle-test", CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC: "1", CLAUDE_CODE_MAX_RETRIES: "0" };
if (process.env.OPT_OUT) env.CLAUDE_CODE_DISABLE_UNCHECKED_ACTIONS_ERROR = process.env.OPT_OUT;
let res = null, threw = null;
try {
  for await (const m of query({ prompt: "cree le fichier", options: { cwd: proj, env, permissionMode: "auto", model: "claude-opus-4-8", settingSources: [] } })) {
    if (m.type === "system" && m.subtype === "permission_denied") console.log("permission_denied:", JSON.stringify(m).slice(0, 300));
    if (m.type === "result") res = m;
  }
} catch (e) { threw = e; }
if (res) console.log("result:", JSON.stringify({ subtype: res.subtype, is_error: res.is_error, result: String(res.result).slice(0, 160), permission_denials: res.permission_denials }).slice(0, 700));
console.log("query() a leve:", threw ? `${threw.constructor.name}: ${String(threw.message).slice(0, 300)}` : "non");
