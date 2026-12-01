// usage: node delivery.mjs <version SDK> <fake|bundled|chemin-cli> [argv|initialize|defaut]
// Lance query() avec un serveur MCP stdio dont env contient VEILLE_SONDE=valeur-factice-de-test.
const [ver, cli, mode = "defaut"] = process.argv.slice(2);
const { query } = await import(`/tmp/veille-work-2026-12-01/sdk/v${ver}/node_modules/@anthropic-ai/claude-agent-sdk/sdk.mjs`);
const D = "/tmp/veille-work-2026-12-01/sdk";
const opts = {
  cwd: `${D}/proj`, maxTurns: 1, settingSources: [], permissionMode: "default",
  mcpServers: { sonde: { type: "stdio", command: process.execPath, args: [`${D}/scripts/mcp_server.mjs`], env: { VEILLE_SONDE: "valeur-factice-de-test" } } },
  env: { PATH: process.env.PATH, HOME: process.env.HOME, ANTHROPIC_BASE_URL: "http://127.0.0.1:18941", ANTHROPIC_API_KEY: "fausse-cle-test", CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC: "1" },
  stderr: (s) => { if (/VEILLE_SONDE|error|Error/i.test(s)) process.stdout.write("stderr: " + s.trim().slice(0, 300) + "\n"); },
};
if (mode !== "defaut") opts.mcpServersDelivery = mode;
if (cli === "fake") opts.pathToClaudeCodeExecutable = `${D}/scripts/fake_cli.sh`;
else if (cli !== "bundled") opts.pathToClaudeCodeExecutable = cli;
console.log(`sdk ${ver} | cli ${cli} | mcpServersDelivery ${mode}`);
process.on("warning", (w) => console.log("process warning:", w.message.slice(0, 300)));
try {
  const q = query({ prompt: "dis bonjour", options: opts });
  for await (const m of q) {
    if (m.type === "system" && m.subtype === "init") console.log("init: mcp_servers =", JSON.stringify(m.mcp_servers), "| outils mcp =", JSON.stringify(m.tools.filter((t) => t.startsWith("mcp__"))));
    if (m.type === "result") console.log("result:", m.subtype, JSON.stringify(m.result ?? "").slice(0, 80));
  }
  try { const ir = await q.initializationResult?.(); if (ir) console.log("initializationResult.mcp_servers_applied =", ir.mcp_servers_applied); } catch (e) { console.log("initializationResult: erreur", e.message.slice(0, 200)); }
} catch (e) { console.log("ERREUR:", String(e.message).split("\n")[0].slice(0, 300)); }
