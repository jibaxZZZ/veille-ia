"""usage: python -I probe.py ; montre si une ForwardRef est créée et sous quel nom (instrumentation de typing.ForwardRef)."""
import typing, importlib.metadata as md
import crewai.utilities.pydantic_schema_utils as u
seen = []
orig = u.ForwardRef
def spy(arg, *a, **k):
    seen.append(arg); return orig(arg, *a, **k)
u.ForwardRef = spy
for s in [{"$defs": {"N": {"title": "T1", "type": "object", "properties": {"next": {"anyOf": [{"$ref": "#/$defs/N"}, {"type": "null"}]}}}}, "$ref": "#/$defs/N"},
          {"title": "T2", "type": "object", "properties": {"next": {"$ref": "#"}}},
          {"$defs": {"N": {"title": "T3", "type": "object", "properties": {"kids": {"type": "array", "items": {"$ref": "#/$defs/N"}}}}}, "$ref": "#/$defs/N"},
          {"title": "T4", "type": "object", "properties": {"n": {"$ref": "#/$defs/N"}}, "$defs": {"N": {"title": "T4N", "type": "object", "properties": {"kids": {"type": "array", "items": {"$ref": "#/$defs/N"}}}}}}]:
    try:
        M = u.create_model_from_schema(s); r = M.__name__
    except Exception as e:
        r = f"{type(e).__name__}: {str(e)[:100]}"
    print(md.version("crewai"), s.get("title") or s["$defs"]["N"]["title"], "->", r, "| ForwardRef:", seen); seen.clear()
