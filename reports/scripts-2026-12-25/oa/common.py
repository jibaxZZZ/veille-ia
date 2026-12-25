# modèle factice commun (aucun appel réseau) : enregistre l'entrée reçue à chaque requête
import asyncio
from agents import Usage
from agents.models.interface import Model
from agents.items import ModelResponse
from openai.types.responses import (ResponseOutputMessage, ResponseOutputText, ResponseCompletedEvent,
    Response, ResponseFunctionToolCall)

def msg(text):
    return ResponseOutputMessage(id="m1", type="message", role="assistant", status="completed",
        content=[ResponseOutputText(type="output_text", text=text, annotations=[])])

class Fake(Model):
    def __init__(self, script=None, delay=0.0):
        self.inputs = []; self.script = script or (lambda n, inp: [msg("fin")]); self.delay = delay
    async def get_response(self, system_instructions, input, *a, **k):
        self.inputs.append(input if isinstance(input, str) else list(input))
        if self.delay: await asyncio.sleep(self.delay)
        return ModelResponse(output=self.script(len(self.inputs), input), usage=Usage(), response_id=None)
    async def stream_response(self, system_instructions, input, *a, **k):
        self.inputs.append(input if isinstance(input, str) else list(input))
        if self.delay: await asyncio.sleep(self.delay)
        out = self.script(len(self.inputs), input)
        resp = Response(id="r1", created_at=0, model="fake", object="response", output=out, tool_choice="auto",
                        tools=[], parallel_tool_calls=False)
        yield ResponseCompletedEvent(type="response.completed", response=resp, sequence_number=0)

def user_texts(inp):
    if isinstance(inp, str): return [inp]
    r = []
    for it in inp:
        if isinstance(it, dict) and it.get("role") == "user":
            c = it.get("content"); r.append(c if isinstance(c, str) else str(c))
    return r
