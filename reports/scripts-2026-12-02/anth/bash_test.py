# usage: python -I bash_test.py <cas> ; teste anthropic.lib.tools.agent_toolset.BashSession hors réseau
import sys, os, time, asyncio, anthropic, re
from anthropic.lib.tools.agent_toolset import BashSession
W = "/tmp/veille-work-2026-12-02/anth/wd"; os.makedirs(W, exist_ok=True)
ENV = {"PATH": "/usr/bin:/bin", "HOME": W}
def alive(pid):
    try: os.kill(pid, 0)
    except ProcessLookupError: return False
    st = open(f"/proc/{pid}/stat").read().split()[2]
    return st != "Z"
async def main(case):
    print("anthropic", anthropic.__version__)
    s = await BashSession.start(W, env=ENV)
    if case == "ordre":
        for cmd in ["echo OUT; echo ERR >&2", "echo OUT; echo ERR >&2; false"]:
            r = await s.exec(cmd); print(repr(cmd), "->", repr(r.output), "exit", r.exit_code)
    elif case == "timeout":
        t0 = time.time()
        try:
            await s.exec("sleep 300 & echo $! > bg.pid; echo avant; sleep 30", timeout=2)
            print("pas de TimeoutError")
        except TimeoutError as e:
            print(f"TimeoutError après {time.time()-t0:.1f}s, message={str(e)!r}")
        await asyncio.sleep(1)
        pid = int(open(f"{W}/bg.pid").read()); print("job de fond", pid, "vivant:", alive(pid), "| shell fermé:", s.closed)
        try:
            r = await s.exec("echo apres"); print("appel suivant ->", repr(r.output), r.exit_code)
        except Exception as e: print("appel suivant ->", type(e).__name__, e)
        if alive(pid): os.kill(pid, 9); print("(job tué à la main)")
    elif case == "annul":
        task = asyncio.create_task(s.exec("sleep 300 & echo $! > bg2.pid; sleep 30"))
        await asyncio.sleep(1.5); task.cancel()
        try: await task
        except asyncio.CancelledError: print("CancelledError reçue")
        await asyncio.sleep(1)
        pid = int(open(f"{W}/bg2.pid").read()); print("job de fond", pid, "vivant:", alive(pid), "| shell fermé:", s.closed)
        if alive(pid): os.kill(pid, 9); print("(job tué à la main)")
    elif case == "long":
        r = await s.exec("head -c 100000 /dev/zero | tr '\\0' a; echo; echo FIN")
        print("longueur sortie:", len(r.output), "exit", r.exit_code)
        print("début:", repr(r.output[:20]), "| fin:", repr(r.output[-160:]))
        m = re.search(r"(/\S+\.txt)", r.output[-400:])
        if m:
            p = m.group(1); print("fichier:", p, "taille:", os.path.getsize(p), "contient FIN:", open(p).read().rstrip().endswith("FIN"))
    await s.close()
    if case == "long" and m: print("fichier existe après close:", os.path.exists(p))
asyncio.run(main(sys.argv[1]))
