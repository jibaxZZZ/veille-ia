import sys, typing
import crewai.utilities.pydantic_schema_utils as m
orig = m.ForwardRef
def spy(arg, *a, **k):
    print("ForwardRef créé avec :", repr(arg)[:120]); return orig(arg, *a, **k)
m.ForwardRef = spy
sys.argv = [sys.argv[0], sys.argv[1]]
exec(open(sys.argv[0].replace("debug_fr.py","schema_inject.py")).read())
