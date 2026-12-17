// usage: MODE=abort|copy|mcp node opts.mjs <dossier_sdk> <dossier_projet>
// abort : abortController déjà annulé ; copy : options modifiées après query() ; mcp : setMcpServers avec configs invalides.
const [sdkDir, proj] = process.argv.slice(2);
const sdkMod = await import(`${sdkDir}/node_modules/@anthropic-ai/claude-agent-sdk/sdk.mjs`); const { query } = sdkMod;
const fs = await import("node:fs");
const W = process.env.WRAPLOG; fs.writeFileSync(W, ""); fs.rmSync(W + ".stdin", { force: true });
const env = { PATH: process.env.PATH, HOME: process.env.HOME, ANTHROPIC_BASE_URL: process.env.ANTHROPIC_BASE_URL, WRAPLOG: W, REAL: process.env.REAL,
  ANTHROPIC_API_KEY: "fausse-cle-test", CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC: "1", CLAUDE_CODE_MAX_RETRIES: "0" };
const base = { cwd: proj, env, model: "claude-opus-4-8", settingSources: [], pathToClaudeCodeExecutable: process.env.WRAP };
const mode = process.env.MODE;
const lances = () => fs.readFileSync(W, "utf8").split("\n").filter(Boolean);
if (mode === "abort") {
  const ac = new AbortController(); ac.abort();
  let n = 0, err = null;
  try { for await (const m of query({ prompt: "bonjour", options: { ...base, abortController: ac } })) n++; } catch (e) { err = e; }
  await new Promise(r => setTimeout(r, 1500));
  console.log(`messages: ${n} | erreur: ${err ? err.name + " (" + err.constructor.name + ", instanceof AbortError exporté: " + (err instanceof (sdkMod.AbortError || class {})) + "): " + String(err.message).slice(0, 120) : "aucune"} | processus lancés: ${lances().length}`);
}
if (mode === "copy") {
  const options = { ...base, allowedTools: ["Read"], disallowedTools: ["WebFetch"], agents: { relecteur: { description: "relit", prompt: "Tu relis." } },
    mcpServers: { srv_a: { type: "stdio", command: "/bin/true" } } };
  const q = query({ prompt: "bonjour", options });
  if (process.env.DELAY) await new Promise(r => setTimeout(r, +process.env.DELAY));
  options.allowedTools.push("ZZMUTE_ALLOW"); options.disallowedTools.length = 0; options.model = "zz-modele-mute";
  options.agents.zzagent_mute = { description: "ajout apres query", prompt: "x" }; options.agents.relecteur.description = "ZZDESC_MUTEE";
  options.mcpServers.zzsrv_mute = { type: "stdio", command: "/bin/true" };
  let res = null, err = null;
  try { for await (const m of q) if (m.type === "result") { res = m; break; } } catch (e) { err = e; }
  const l = lances().join(" ");
  console.log(`result: ${res ? res.subtype : "aucun"} | erreur: ${err ? String(err.message).slice(0, 120) : "non"}`);
  const sin = fs.existsSync(W + ".stdin") ? fs.readFileSync(W + ".stdin", "utf8") : "";
  console.log(`stdin: ${sin.length} o | agent relecteur envoyé: ${sin.includes("relecteur")} | zzagent_mute: ${sin.includes("zzagent_mute")} | ZZDESC_MUTEE: ${sin.includes("ZZDESC_MUTEE")} | srv_a: ${l.includes("srv_a") || sin.includes("srv_a")} | zzsrv_mute (argv ou stdin): ${l.includes("zzsrv_mute") || sin.includes("zzsrv_mute")}`);
  console.log(`argv contient ZZMUTE_ALLOW: ${l.includes("ZZMUTE_ALLOW")} | --disallowedTools WebFetch: ${/--disallowedTools[ =]WebFetch/.test(l)} | zz-modele-mute: ${l.includes("zz-modele-mute")} | claude-opus-4-8: ${l.includes("claude-opus-4-8")}`);
}
if (mode === "mcp") {
  let release; const gate = new Promise(r => (release = r));
  async function* prompt() { await gate; }
  const q = query({ prompt: prompt(), options: base });
  const it = q[Symbol.asyncIterator]();
  const pump = (async () => { const out = []; try { for (;;) { const { value, done } = await it.next(); if (done) { out.push("FIN"); break; } out.push(value.type + (value.subtype ? "/" + value.subtype : "")); } } catch (e) { out.push("LEVE: " + String(e.message).slice(0, 120)); } return out; })();
  const cases = { bad_command: { type: "stdio", command: "" }, bad_args: { type: "stdio", command: "true", args: "pas-un-tableau" }, bad_url: { type: "http", url: "pas une url" }, sans_args: { type: "stdio", command: "/bin/true" } };
  for (const [name, cfg] of Object.entries(cases)) {
    try { const r = await Promise.race([q.setMcpServers({ [name]: cfg }), new Promise((_, j) => setTimeout(() => j(new Error("delai 20 s")), 20000))]);
      console.log(`${name}: added=${JSON.stringify(r.added)} errors=${JSON.stringify(r.errors).slice(0, 200)}`);
    } catch (e) { console.log(`${name}: LEVE ${String(e.message).slice(0, 160)}`); }
  }
  try { const s = await Promise.race([q.mcpServerStatus(), new Promise((_, j) => setTimeout(() => j(new Error("delai 10 s")), 10000))]); console.log("session vivante, mcpServerStatus:", JSON.stringify(s.map(x => [x.name, x.status])).slice(0, 200)); }
  catch (e) { console.log("mcpServerStatus LEVE:", String(e.message).slice(0, 160)); }
  release(); q.close?.(); const out = await Promise.race([pump, new Promise(r => setTimeout(() => r(["delai"]), 5000))]);
  console.log("messages:", out.slice(0, 8).join(","));
}
