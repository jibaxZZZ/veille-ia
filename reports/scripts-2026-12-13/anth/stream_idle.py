# usage: python -I stream_idle.py <port> [sync|async]  — mesure le délai avant APITimeoutError sur un flux muet
import anthropic, time, sys, asyncio
port=sys.argv[1]; mode=sys.argv[2] if len(sys.argv)>2 else "sync"
kw=dict(api_key="fausse-cle-test",base_url=f"http://127.0.0.1:{port}",max_retries=0)
print("anthropic",anthropic.__version__,mode,flush=True)
t0=time.monotonic()
try:
    if mode=="sync":
        with anthropic.Anthropic(**kw).messages.stream(model="m-x",max_tokens=16,messages=[{"role":"user","content":"x"}]) as s:
            for ev in s: print(f"{time.monotonic()-t0:7.1f}s événement {ev.type}",flush=True)
    else:
        async def main():
            async with anthropic.AsyncAnthropic(**kw).messages.stream(model="m-x",max_tokens=16,messages=[{"role":"user","content":"x"}]) as s:
                async for ev in s: print(f"{time.monotonic()-t0:7.1f}s événement {ev.type}",flush=True)
        asyncio.run(main())
    print(f"{time.monotonic()-t0:7.1f}s fin normale")
except Exception as e:
    print(f"{time.monotonic()-t0:7.1f}s exception {type(e).__module__}.{type(e).__name__}: {str(e)[:120]}")
