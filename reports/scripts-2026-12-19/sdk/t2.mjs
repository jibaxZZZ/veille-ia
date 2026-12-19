// usage: MODE=sys|resolve node t2.mjs <dossier_sdk> <dossier_projet>
// sys : systemPrompt fait d'espaces (le faux serveur consigne le champ system) ; resolve : resolveSettings() avec disableAllHooks true (utilisateur) et false (projet), apiKeyHelper de projet.
import fs from "node:fs";
const [sdkDir, proj] = process.argv.slice(2);
const sdk = await import(`${sdkDir}/node_modules/@anthropic-ai/claude-agent-sdk/sdk.mjs`);
const env = { PATH: process.env.PATH, HOME: process.env.HOME, ANTHROPIC_BASE_URL: process.env.ANTHROPIC_BASE_URL,
  ANTHROPIC_API_KEY: "fausse-cle-test", CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC: "1", CLAUDE_CODE_MAX_RETRIES: "0" };
const mode = process.env.MODE;
if (mode === "sys") {
  let res = null, err = null;
  try { for await (const m of sdk.query({ prompt: "bonjour", options: { cwd: proj, env, model: "claude-opus-4-8", settingSources: [], systemPrompt: "   \n  " } })) if (m.type === "result") res = m; } catch (e) { err = e; }
  console.log(`result.subtype=${res?.subtype} is_error=${res?.is_error} result=${JSON.stringify(res?.result)?.slice(0, 120)} | erreur: ${err ? String(err.message).slice(0, 120) : "non"}`);
}
if (mode === "resolve") {
  fs.mkdirSync(`${process.env.HOME}/.claude`, { recursive: true });
  fs.writeFileSync(`${process.env.HOME}/.claude/settings.json`, JSON.stringify({ disableAllHooks: true }));
  fs.mkdirSync(`${proj}/.claude`, { recursive: true });
  fs.writeFileSync(`${proj}/.claude/settings.json`, JSON.stringify({ disableAllHooks: false, apiKeyHelper: "echo cle-projet" }));
  const r = await sdk.resolveSettings({ cwd: proj });
  console.log("effective.disableAllHooks =", JSON.stringify(r.effective.disableAllHooks), "| provenance:", JSON.stringify(r.provenance.disableAllHooks));
  console.log("effective.apiKeyHelper =", JSON.stringify(r.effective.apiKeyHelper), "| provenance:", JSON.stringify(r.provenance.apiKeyHelper));
  const extra = Object.keys(r).filter(k => !["effective", "provenance"].includes(k));
  console.log("autres clés du résultat:", JSON.stringify(extra));
  for (const k of extra) console.log(`  ${k}:`, JSON.stringify(r[k]).slice(0, 300));
}
process.exit(0);
