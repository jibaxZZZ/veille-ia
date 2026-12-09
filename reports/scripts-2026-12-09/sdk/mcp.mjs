// usage: node mcp.mjs <dossier_sdk> ; createSdkMcpServer({name, tools}) + tool(), puis affiche le type de .instance et tout avertissement émis.
const [sdkDir] = process.argv.slice(2);
process.on("warning", w => console.log("process warning:", w.name, String(w.message).slice(0, 200)));
const origWarn = console.warn; console.warn = (...a) => console.log("console.warn:", a.join(" ").slice(0, 250));
const { createSdkMcpServer, tool } = await import(`${sdkDir}/node_modules/@anthropic-ai/claude-agent-sdk/sdk.mjs`);
const { z } = await import(`${sdkDir}/node_modules/zod/index.js`);
const t = tool("echo", "renvoie le texte", { texte: z.string() }, async a => ({ content: [{ type: "text", text: a.texte }] }));
const s = createSdkMcpServer({ name: "demo", tools: [t] });
console.log("type:", s.type, "| instance:", s.instance?.constructor?.name, "| a server.connect:", typeof s.instance?.connect);
await new Promise(r => setTimeout(r, 200));
