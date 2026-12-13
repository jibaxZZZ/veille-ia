# usage: python -I parse.py  (contre le faux endpoint 127.0.0.1:18995)
import anthropic
c=anthropic.Anthropic(api_key="fausse-cle-test",base_url="http://127.0.0.1:18995",max_retries=0)
print("anthropic",anthropic.__version__)
for model,fmt in [("m-list",list[int]),("m-zero",int),("m-false",bool),("m-one",int),("m-full",list[int])]:
    r=c.messages.parse(model=model,max_tokens=16,messages=[{"role":"user","content":"x"}],output_format=fmt)
    print(f"{model:8} texte={r.content[0].text!r:8} bloc.parsed_output={r.content[0].parsed_output!r:8} message.parsed_output={r.parsed_output!r}")
