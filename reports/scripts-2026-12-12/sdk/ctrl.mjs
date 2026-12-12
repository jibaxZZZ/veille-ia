// usage: MODE=prompt|stream|env node ctrl.mjs <dossier_sdk> <dossier_projet> <cli>
// Flux de prompt : message 1, attente du 1er résultat, puis un élément non-utilisateur, puis message 2.
// prompt : control_request set_model "modele-injecte" dans le générateur passé à query() ;
// stream : le même élément via Query.streamInput() ; env : élément update_environment_variables.
const [sdkDir, proj, cli] = process.argv.slice(2); const MODE = process.env.MODE;
process.on("warning", w => console.log("node warning:", w.name, String(w.message).slice(0, 200)));
const { query } = await import(`${sdkDir}/node_modules/@anthropic-ai/claude-agent-sdk/sdk.mjs`);
const env = { PATH: process.env.PATH, HOME: process.env.HOME, ANTHROPIC_BASE_URL: process.env.ANTHROPIC_BASE_URL,
  ANTHROPIC_API_KEY: "fausse-cle-test", CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC: "1", CLAUDE_CODE_MAX_RETRIES: "0" };
const user = t => ({ type: "user", message: { role: "user", content: t }, parent_tool_use_id: null, session_id: "" });
const item = MODE === "env" ? { type: "update_environment_variables", variables: { VEILLE_VAR: "x" } }
  : { type: "control_request", request_id: "req-veille-1", request: { subtype: "set_model", model: "modele-injecte" } };
let first; const firstDone = new Promise(r => first = r); let q;
async function* gen() {
  yield user("message 1"); await firstDone;
  if (MODE === "stream") { try { await q.streamInput((async function* () { yield item; })()); console.log("streamInput: accepte"); } catch (e) { console.log("streamInput a leve:", e.constructor.name, e.message); } }
  else yield item;
  yield user("message 2");
}
q = query({ prompt: gen(), options: { cwd: proj, env, model: "claude-opus-4-8", settingSources: [], pathToClaudeCodeExecutable: cli, tools: [], settingsDelivery: "argv" } });
let n = 0, threw = null;
try { for await (const m of q) if (m.type === "result") { n++; console.log(`result ${n}:`, m.subtype, "is_error=", m.is_error); if (n === 1) first(); if (n === 2) break; } }
catch (e) { threw = e; first(); }
console.log("query() a leve:", threw ? `${threw.constructor.name}: ${String(threw.message).slice(0, 200)}` : "non");
