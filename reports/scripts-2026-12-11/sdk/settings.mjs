// usage: DELIV=argv|initialize|unset node settings.mjs <dossier_sdk> <dossier_projet> <wrapper>
// query() avec settings inline { permissions: { deny: ["Bash"] }, env: { VEILLE_FAUX_SECRET: "valeur-factice-123" } }
// et pathToClaudeCodeExecutable = wrapper qui consigne argv. Affiche avertissements Node, résultat, erreurs.
const [sdkDir, proj, wrapper] = process.argv.slice(2);
process.on("warning", w => console.log("node warning:", w.name, String(w.message).slice(0, 220)));
const { query } = await import(`${sdkDir}/node_modules/@anthropic-ai/claude-agent-sdk/sdk.mjs`);
const env = { PATH: process.env.PATH, HOME: process.env.HOME, ANTHROPIC_BASE_URL: process.env.ANTHROPIC_BASE_URL,
  ANTHROPIC_API_KEY: "fausse-cle-test", CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC: "1", CLAUDE_CODE_MAX_RETRIES: "0",
  ARGV_LOG: process.env.ARGV_LOG, REAL_CLI: process.env.REAL_CLI };
const options = { cwd: proj, env, model: "claude-opus-4-8", settingSources: [], pathToClaudeCodeExecutable: wrapper,
  allowedTools: ["Bash"],
  settings: { permissions: { deny: ["Bash"] }, env: { VEILLE_FAUX_SECRET: "valeur-factice-123" } },
  stderr: d => String(d).split("\n").filter(Boolean).forEach(l => console.log("stderr:", l.slice(0, 220))) };
if (process.env.NODENY) options.settings.permissions.deny = [];
if (process.env.DELIV !== "unset") options.settingsDelivery = process.env.DELIV;
let threw = null;
try {
  for await (const m of query({ prompt: "lance echo", options })) {
    if (m.type === "system" && m.subtype === "init") console.log("init tools contient Bash:", m.tools.includes("Bash"));
    if (m.type === "result") console.log("result:", m.subtype, "is_error=", m.is_error);
  }
} catch (e) { threw = e; }
console.log("query() a leve:", threw ? `${threw.constructor.name}: ${String(threw.message).slice(0, 250)}` : "non");
