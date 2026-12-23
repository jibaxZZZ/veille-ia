# URI légitime x://A/q/A avec A de longueur croissante : correspond-elle encore ?
import sys, fastmcp
from fastmcp.resources.template import match_uri_template
print("fastmcp", fastmcp.__version__)
for n in [int(a) for a in sys.argv[1:]]:
    A = "a" * n
    r = match_uri_template(f"x://{A}/q/{A}", "x://{a*}/{b*}/{a*}")
    print(f"segment={n} car. -> {'correspond' if r else 'None'}")
