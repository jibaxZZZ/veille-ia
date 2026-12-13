# usage: python -I bedrock.py <n_requetes> [sync|async] — AnthropicBedrock contre le faux endpoint, profil AWS à credential_process
import anthropic, sys, asyncio
n=int(sys.argv[1]); mode=sys.argv[2] if len(sys.argv)>2 else "sync"
kw=dict(aws_profile="veille",aws_region="us-east-1",base_url="http://127.0.0.1:18995",max_retries=0)
print("anthropic",anthropic.__version__,mode)
args=dict(model="anthropic.claude-test",max_tokens=8,messages=[{"role":"user","content":"x"}])
if mode=="sync":
    c=anthropic.AnthropicBedrock(**kw)
    for i in range(n): c.messages.create(**args)
else:
    async def main():
        c=anthropic.AsyncAnthropicBedrock(**kw)
        for i in range(n): await c.messages.create(**args)
    asyncio.run(main())
print(n,"requêtes OK")
