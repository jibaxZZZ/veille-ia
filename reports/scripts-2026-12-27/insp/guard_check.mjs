// Extrait du bundle web d'Inspector la fonction isBlockedAddress (garde de fetch) et l'appelle hors réseau.
import { readFileSync } from "node:fs";
import { isIP } from "node:net";
const src = readFileSync(process.argv[2], "utf8");
const start = src.indexOf("const METADATA_IPV4_ADDRESSES");
const end = src.indexOf("function bareHost(");
const code = src.slice(start, end).replaceAll("/* @__PURE__ */ ", "");
class FetchTargetError extends Error {}
const isBlockedAddress = new Function("isIP", "FetchTargetError", code + "\nreturn isBlockedAddress;")(isIP, FetchTargetError);
const cases = [
  ["169.254.169.254", "IPv4 métadonnées (référence)"],
  ["::ffff:169.254.169.254", "IPv4 mappée (déjà bloquée)"],
  ["64:ff9b::a9fe:a9fe", "NAT64 /96 (déjà bloquée)"],
  ["::ffff:0:169.254.169.254", "SIIT ::ffff:0:0/96, pointée"],
  ["::ffff:0:a9fe:a9fe", "SIIT, hexa"],
  ["2002:a9fe:a9fe::", "6to4 -> 169.254.169.254"],
  ["2002:a9fe:a9fe:1234:5678:9abc:def0:1", "6to4 avec suffixe"],
  ["2002:6464:64c8::1", "6to4 -> 100.100.100.200"],
  ["2002:c000:00c0::", "6to4 -> 192.0.0.192"],
  ["::169.254.169.254", "IPv4-compatible, pointée"],
  ["::a9fe:a9fe", "IPv4-compatible, hexa"],
  ["0:0:0:0:0:0:a9fe:a9fe", "IPv4-compatible, forme longue"],
  ["2002:0808:0808::", "6to4 -> 8.8.8.8 (public)"],
  ["::808:808", "IPv4-compatible -> 8.8.8.8 (public)"],
  ["::1", "boucle locale IPv6"],
  ["::", "adresse non spécifiée"],
  ["2001:0:4136:e378:8000:63bf:5601:5601", "Teredo, client 169.254.169.254 (XOR) — hors annonce"],
  ["fe80::1%eth0", "lien-local avec zone"],
  ["2001:db8::1", "IPv6 ordinaire"],
];
for (const [ip, label] of cases) console.log(ip.padEnd(38), (isBlockedAddress(ip) ? "BLOQUÉ" : "autorisé").padEnd(9), label);
