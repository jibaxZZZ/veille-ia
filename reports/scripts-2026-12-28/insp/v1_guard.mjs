// Appelle isBlockedProxyAddress et assertSafeProxyTarget du proxy Inspector v1 (fichier passé en argument).
import { pathToFileURL } from "node:url";
const mod = await import(pathToFileURL(process.argv[2]).href);
const cases = [
  ["169.254.169.254", "IPv4 métadonnées (référence)"],
  ["::ffff:169.254.169.254", "IPv4 mappée (déjà couverte)"],
  ["64:ff9b::a9fe:a9fe", "NAT64 (déjà couverte)"],
  ["::ffff:0:a9fe:a9fe", "SIIT -> 169.254.169.254"],
  ["::ffff:0:169.254.169.254", "SIIT pointée"],
  ["2002:a9fe:a9fe::", "6to4 -> 169.254.169.254"],
  ["2002:a9fe:a9fe:1::1", "6to4 avec suffixe"],
  ["2002:6464:64c8::1", "6to4 -> 100.100.100.200"],
  ["::a9fe:a9fe", "IPv4-compatible -> 169.254.169.254"],
  ["::169.254.169.254", "IPv4-compatible pointée"],
  ["0:0:0:0:0:0:a9fe:a9fe", "IPv4-compatible longue"],
  ["2002:0808:0808::", "6to4 -> 8.8.8.8 (public)"],
  ["::808:808", "IPv4-compatible -> 8.8.8.8 (public)"],
  ["::ffff:0:808:808", "SIIT -> 8.8.8.8 (public)"],
  ["2001:0:4136:e378:8000:63bf:5601:5601", "Teredo, client XOR = 169.254.169.254"],
  ["::1", "boucle IPv6"],
  ["127.0.0.1", "boucle IPv4"],
];
for (const [ip, label] of cases) {
  const v = mod.isBlockedProxyAddress(ip) ? "BLOQUÉ" : "autorisé";
  console.log(ip.padEnd(38), v.padEnd(9), label);
}
for (const u of ["http://[2002:a9fe:a9fe::]/mcp", "http://[::ffff:0:a9fe:a9fe]:80/sse"]) {
  try { await mod.assertSafeProxyTarget(new URL(u)); console.log("assertSafeProxyTarget", u, "-> accepté"); }
  catch (e) { console.log("assertSafeProxyTarget", u, "->", e.name, e.message); }
}
