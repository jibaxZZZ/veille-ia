// Serveur MCP stdio minimal (JSON-RPC ligne par ligne) : un outil "sonde_veille". Affiche sur stderr la valeur de VEILLE_SONDE reçue.
import readline from "node:readline";
process.stderr.write(`mcp_server VEILLE_SONDE=${process.env.VEILLE_SONDE}\n`);
const rl = readline.createInterface({ input: process.stdin });
const send = (o) => process.stdout.write(JSON.stringify(o) + "\n");
rl.on("line", (l) => { let m; try { m = JSON.parse(l); } catch { return; }
  if (m.id === undefined) return;
  if (m.method === "initialize") send({ jsonrpc: "2.0", id: m.id, result: { protocolVersion: m.params?.protocolVersion ?? "2025-06-18", capabilities: { tools: {} }, serverInfo: { name: "sonde", version: "0.0.1" } } });
  else if (m.method === "tools/list") send({ jsonrpc: "2.0", id: m.id, result: { tools: [{ name: "sonde_veille", description: "outil de test", inputSchema: { type: "object", properties: {} } }] } });
  else send({ jsonrpc: "2.0", id: m.id, result: {} });
});
