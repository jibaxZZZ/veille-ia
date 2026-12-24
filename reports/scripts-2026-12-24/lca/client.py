# with_structured_output(json_schema) contre le faux serveur ; argv[1] = cas
import sys
from pydantic import BaseModel
from langchain_anthropic import ChatAnthropic
import langchain_anthropic
class Ville(BaseModel):
    ville: str
    pop: int
case = sys.argv[1]
llm = ChatAnthropic(model="claude-opus-5-6", api_key="fausse-cle-test", base_url="http://127.0.0.1:18992", max_retries=0)
print("langchain_anthropic", langchain_anthropic.__version__, "cas", case)
try:
    if case == "invoke":
        print("résultat:", repr(llm.with_structured_output(Ville, method="json_schema").invoke("Paris ?")))
    elif case == "raw":
        r = llm.with_structured_output(Ville, method="json_schema", include_raw=True).invoke("Paris ?")
        print("parsed:", repr(r["parsed"]), "| parsing_error:", repr(r["parsing_error"])[:160], "| stop_reason:", r["raw"].response_metadata.get("stop_reason"))
    elif case == "stream":
        for chunk in llm.with_structured_output(Ville, method="json_schema").stream("Paris ?"):
            print("chunk:", repr(chunk))
        print("fin du flux sans exception")
except Exception as e:
    print("EXCEPTION", type(e).__name__, str(e)[:220].replace("\n", " "))
