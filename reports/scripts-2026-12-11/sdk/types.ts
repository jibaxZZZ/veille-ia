// Vérifie que l'option settingsDelivery est acceptée par les types du SDK (chemin relatif résolu par tsconfig paths)
import type { Options } from "sdk";
const o: Options = { settingsDelivery: "initialize", settings: { permissions: { deny: ["Bash"] } } };
export default o;
