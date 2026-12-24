# appelle la fonction d'exécution réelle approval.tool_policy.tool_policy_block (sans lancer d'outil)
import sys
sys.path.insert(0, sys.argv[1])
from approval.tool_policy import tool_policy_block
cases = [("send_message", {"target": "telegram:123"}), ("send_message", {"target": "slack:1"}),
         ("web_search", {"q": "x"}), ("send_email", {"to": "Bob <bad@blocked.example>"})]
for name, args in cases:
    r = tool_policy_block(name, args, approval_callback=None)
    print(name, args, "->", "None (autorisé)" if r is None else r[:170])
