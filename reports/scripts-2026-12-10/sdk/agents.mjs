// usage: BAD=<variante> node agents.mjs <dossier_sdk> <dossier_projet>
// query() avec agents = { bon: valide, mauvais: <variante invalide> } vers le faux endpoint ; affiche les agents
// annoncés dans le message init, les messages système/avertissements et les lignes stderr de la CLI.
const [sdkDir, proj] = process.argv.slice(2);
const { query } = await import(`${sdkDir}/node_modules/@anthropic-ai/claude-agent-sdk/sdk.mjs`);
const env = { PATH: process.env.PATH, HOME: process.env.HOME, ANTHROPIC_BASE_URL: process.env.ANTHROPIC_BASE_URL,
  ANTHROPIC_API_KEY: "fausse-cle-test", CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC: "1", CLAUDE_CODE_MAX_RETRIES: "0" };
const bad = { sans_prompt: { description: "x" }, description_nombre: { description: 42, prompt: "p" },
  outils_chaine: { description: "x", prompt: "p", tools: "Read" }, modele_inconnu: { description: "x", prompt: "p", model: 12 } }[process.env.BAD];
const agents = { bon: { description: "agent valide", prompt: "tu es un agent valide" } };
if (bad) agents.mauvais = bad;
const options = { cwd: proj, env, model: "claude-opus-4-8", settingSources: [], agents,
  stderr: d => String(d).split("\n").filter(Boolean).forEach(l => console.log("stderr:", l.slice(0, 220))) };
let threw = null;
try {
  for await (const m of query({ prompt: "bonjour", options })) {
    if (m.type === "system" && m.subtype === "init") console.log("init agents:", JSON.stringify(m.agents));
    else if (m.type === "system") console.log("system", m.subtype, JSON.stringify(m).slice(0, 250));
    if (m.type === "result") console.log("result:", m.subtype, "is_error=", m.is_error);
  }
} catch (e) { threw = e; }
console.log("query() a leve:", threw ? `${threw.constructor.name}: ${String(threw.message).slice(0, 250)}` : "non");
