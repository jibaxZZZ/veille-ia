// usage: [CB=allow|deny] [RULE=1] node mv.mjs <dossier_sdk> <dossier_projet>
// query() en permissionMode 'acceptEdits' vers le faux endpoint (qui propose Bash "$MOCKCMD").
// CB -> canUseTool qui consigne son appel et répond allow/deny. RULE=1 -> allowedTools ["Bash(mv *)"].
const [sdkDir, proj] = process.argv.slice(2);
const { query } = await import(`${sdkDir}/node_modules/@anthropic-ai/claude-agent-sdk/sdk.mjs`);
const env = { PATH: process.env.PATH, HOME: process.env.HOME, ANTHROPIC_BASE_URL: process.env.ANTHROPIC_BASE_URL,
  ANTHROPIC_API_KEY: "fausse-cle-test", CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC: "1", CLAUDE_CODE_MAX_RETRIES: "0" };
const options = { cwd: proj, env, permissionMode: "acceptEdits", model: "claude-opus-4-8", settingSources: [] };
if (process.env.RULE) options.allowedTools = ["Bash(mv *)"];
let calls = 0;
if (process.env.CB) options.canUseTool = async (name, input, o) => {
  calls++;
  console.log("canUseTool appele:", name, JSON.stringify(input.command), "suggestions=", JSON.stringify(o.suggestions || []).slice(0, 200));
  return process.env.CB === "allow" ? { behavior: "allow", updatedInput: input } : { behavior: "deny", message: "refuse par l'humain factice" };
};
let res = null, threw = null;
try {
  for await (const m of query({ prompt: "renomme", options })) { if (m.type === "result") res = m; }
} catch (e) { threw = e; }
if (res) console.log("result:", JSON.stringify({ subtype: res.subtype, is_error: res.is_error, permission_denials: res.permission_denials }).slice(0, 400));
console.log("canUseTool appels:", calls, "| query() a leve:", threw ? `${threw.constructor.name}: ${String(threw.message).slice(0, 200)}` : "non");
