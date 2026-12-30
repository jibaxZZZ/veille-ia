"""usage: python -I fwdref4.py ; même chose que fwdref3 mais avec un $ref direct (sans anyOf), où la ForwardRef vaut exactement name.title()."""
import importlib.metadata as md
from crewai.utilities.pydantic_schema_utils import create_model_from_schema
print("crewai", md.version("crewai"))
def rec(prop):
    return {"title": "Root", "type": "object", "properties": {"v": {"type": "integer"}, prop: {"$ref": "#"}}}
for prop in ["1/0", "a b", "len", "Root.Model_Fields", "9" * 5 + "**2"]:
    try:
        M = create_model_from_schema(rec(prop))
        r = f"modèle créé, annotation = {M.model_fields[prop].annotation!r}"[:110]
    except Exception as e:
        r = f"{type(e).__name__}: {str(e)[:100]}"
    print(f"propriété {prop!r} (ForwardRef {prop.title()!r}) ->", r)
