// usage: MODE=result|sess|mcp node t.mjs <dossier_sdk> <dossier_projet>
// result : réponse finale multi-blocs (MOCKFINAL côté faux serveur) ; sess : rename/tag/delete d'une session inexistante ; mcp : setMcpServers avec type vide/null.
const [sdkDir, proj] = process.argv.slice(2);
const sdk = await import(`${sdkDir}/node_modules/@anthropic-ai/claude-agent-sdk/sdk.mjs`); const { query } = sdk;
const env = { PATH: process.env.PATH, HOME: process.env.HOME, ANTHROPIC_BASE_URL: process.env.ANTHROPIC_BASE_URL,
  ANTHROPIC_API_KEY: "fausse-cle-test", CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC: "1", CLAUDE_CODE_MAX_RETRIES: "0" };
const base = { cwd: proj, env, model: "claude-opus-4-8", settingSources: [] };
const mode = process.env.MODE;
if (mode === "result") {
  let res = null, err = null;
  try { for await (const m of query({ prompt: "bonjour", options: base })) if (m.type === "result") res = m; } catch (e) { err = e; }
  console.log(`result.subtype=${res?.subtype} is_error=${res?.is_error} result=${JSON.stringify(res?.result)} | erreur: ${err ? String(err.message).slice(0, 120) : "non"}`);
}
if (mode === "sess") {
  const id = "11111111-2222-4333-8444-555555555555";
  for (const [n, f] of [["renameSession", () => sdk.renameSession(id, "titre")], ["tagSession", () => sdk.tagSession(id, "t")], ["deleteSession", () => sdk.deleteSession(id)], ["renameSession(id non UUID)", () => sdk.renameSession("pas-un-uuid", "titre")]]) {
    try { await f(); console.log(`${n}: pas d'erreur`); }
    catch (e) { console.log(`${n}: ${e.constructor.name} code=${JSON.stringify(e.code)} message=${String(e.message).slice(0, 110)}`); }
  }
}
if (mode === "mcp") {
  let release; const gate = new Promise(r => (release = r));
  async function* prompt() { await gate; }
  const q = query({ prompt: prompt(), options: base });
  const cases = { type_vide: { type: "", command: "/bin/true" }, type_null: { type: null, command: "/bin/true" }, type_absent: { command: "/bin/true" }, type_inconnu: { type: "zz", command: "/bin/true" } };
  for (const [name, cfg] of Object.entries(cases)) {
    try { const r = await Promise.race([q.setMcpServers({ [name]: cfg }), new Promise((_, j) => setTimeout(() => j(new Error("delai 20 s")), 20000))]);
      console.log(`${name}: added=${JSON.stringify(r.added)} errors=${JSON.stringify(r.errors).slice(0, 200)}`);
    } catch (e) { console.log(`${name}: LEVE ${String(e.message).slice(0, 160)}`); }
  }
  try { const s = await Promise.race([q.mcpServerStatus(), new Promise((_, j) => setTimeout(() => j(new Error("delai 10 s")), 10000))]); console.log("session vivante, mcpServerStatus:", JSON.stringify(s.map(x => [x.name, x.status])).slice(0, 200)); }
  catch (e) { console.log("mcpServerStatus LEVE:", String(e.message).slice(0, 160)); }
  release(); q.close?.();
}
process.exit(0);
