# usage: python -I t_diff.py <mixed|ambig|ambig2|ambig3|unique> : applique un diff V4A avec agents.apply_diff et affiche le résultat brut (repr)
import sys, agents
from agents.apply_diff import apply_diff
cas = sys.argv[1]; print("openai-agents", agents.__version__ if hasattr(agents, "__version__") else "?", "cas", cas)
if cas == "mixed":
    inp = "l1\r\nl2\nl3\r\nl4\n"
    diff = " l1\n-l2\n+L2\n l3\n"
elif cas in ("ambig", "unique"):
    inp = "class A:\n    def run():\n        return 1\nclass B:\n    def run():\n        return 1\n"
    diff = "@@     def run():\n-        return 1\n+        return 2\n" if cas == "ambig" else "@@ class B:\n@@     def run():\n-        return 1\n+        return 2\n"
elif cas == "ambig2":
    inp = "x = 0\n# bloc\ny = 1\nz = 9\n# bloc\ny = 1\nz = 9\n"
    diff = "@@ # bloc\n-y = 1\n+y = 2\n z = 9\n"
elif cas == "ambig3":
    inp = "class A:\n    def run():\n        return 1\n    def run():\n        return 1\n"
    diff = "@@ class A:\n@@     def run():\n-        return 1\n+        return 2\n"
print("entrée :", repr(inp))
try:
    print("sortie :", repr(apply_diff(inp, diff)))
except Exception as e:
    print("EXCEPTION", type(e).__name__, str(e)[:200])
