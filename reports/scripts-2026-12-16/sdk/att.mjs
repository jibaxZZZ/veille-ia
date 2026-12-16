// usage: [MODE=image|pdf|texte] node att.mjs <dossier_sdk> <dossier_projet>
// query() avec un message utilisateur (texte + image PNG ou PDF en base64) ; hook UserPromptSubmit qui consigne son entrée.
const [sdkDir, proj] = process.argv.slice(2);
const { query } = await import(`${sdkDir}/node_modules/@anthropic-ai/claude-agent-sdk/sdk.mjs`);
const fs = await import("node:fs");
const env = { PATH: process.env.PATH, HOME: process.env.HOME, ANTHROPIC_BASE_URL: process.env.ANTHROPIC_BASE_URL,
  ANTHROPIC_API_KEY: "fausse-cle-test", CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC: "1", CLAUDE_CODE_MAX_RETRIES: "0" };
const PNG = "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg==";
const PDF = Buffer.from("%PDF-1.4\n1 0 obj<<>>endobj\ntrailer<<>>\n%%EOF\n").toString("base64");
const mode = process.env.MODE || "image";
const content = [{ type: "text", text: "MARQ decris la piece jointe" }];
if (mode === "image") content.push({ type: "image", source: { type: "base64", media_type: "image/png", data: PNG } });
if (mode === "pdf") content.push({ type: "document", source: { type: "base64", media_type: "application/pdf", data: PDF } });
async function* prompt() { yield { type: "user", message: { role: "user", content }, parent_tool_use_id: null, session_id: "" }; }
const hook = async (input) => {
  console.log("hook UserPromptSubmit cles:", Object.keys(input).sort().join(","));
  console.log("hook prompt:", JSON.stringify(input.prompt));
  const a = input.attachments;
  console.log("hook attachments:", a === undefined ? "ABSENT" : JSON.stringify(a, (k, v) => (typeof v === "string" && v.length > 400 ? v.slice(0, 40) + `…(${v.length} car.)` : v)).slice(0, 600));
  for (const x of Array.isArray(a) ? a : []) for (const k of ["path", "file_path", "filePath"]) if (x?.[k]) console.log(`fichier ${k} existe: ${fs.existsSync(x[k])} | taille: ${fs.existsSync(x[k]) ? fs.statSync(x[k]).size : "-"} o`);
  return {};
};
const options = { cwd: proj, env, model: "claude-opus-4-8", settingSources: [], hooks: { UserPromptSubmit: [{ hooks: [hook] }] } };
let res = null, threw = null;
try { for await (const m of query({ prompt: prompt(), options })) if (m.type === "result") { res = m; break; } } catch (e) { threw = e; }
console.log("result:", res ? JSON.stringify({ subtype: res.subtype, is_error: res.is_error }) : "aucun", "| query() a leve:", threw ? String(threw.message).slice(0, 200) : "non");
