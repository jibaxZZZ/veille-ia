# usage: python3 -I sdkint.py <version> [matcher]   (matcher facultatif du hook Interrupt)
# Pilote claude en stream-json (comme le SDK) : message utilisateur, puis control_request interrupt après 8 s.
# Affiche les messages reçus (type/subtype), les hooks Interrupt et le code de sortie.
import json, os, subprocess, sys, time, threading
D = "/tmp/veille-work-2026-12-03/cc"; v = sys.argv[1]; M = sys.argv[2] if len(sys.argv) > 2 else None; tag = f"{v}-sdk" + (f"-{M}" if M else ""); H = f"{D}/home-{tag}"
os.makedirs(H + "/.claude", exist_ok=True); open(f"{D}/logs/hook-{tag}.jsonl", "w").close()
json.dump({"hooks": {"Interrupt": [{**({"matcher": M} if M else {}), "hooks": [{"type": "command", "command": f"HOOKV={tag} {D}/scripts/hook.sh"}]}]}}, open(H + "/.claude/settings.json", "w"))
log = f"{D}/logs/mock-{tag}.log"; open(log, "w").close()
mp = subprocess.Popen(["python3", "-I", f"{D}/scripts/mock_api.py", "18944", log, "bash"]); time.sleep(1)
env = {"PATH": "/opt/node22/bin:/usr/bin:/bin", "HOME": H, "ANTHROPIC_BASE_URL": "http://127.0.0.1:18944", "ANTHROPIC_API_KEY": "fausse-cle-test",
       "CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC": "1", "CLAUDE_CODE_MAX_RETRIES": "0"}
p = subprocess.Popen([f"{D}/v{v}/node_modules/.bin/claude", "-p", "--input-format", "stream-json", "--output-format", "stream-json", "--verbose", "--allowedTools", "Bash"],
                     cwd=f"{D}/proj", env=env, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
out = []
threading.Thread(target=lambda: [out.append(l) for l in p.stdout], daemon=True).start()
p.stdin.write(json.dumps({"type": "user", "message": {"role": "user", "content": "lance la commande"}}) + "\n"); p.stdin.flush()
time.sleep(8)
p.stdin.write(json.dumps({"type": "control_request", "request_id": "int-1", "request": {"subtype": "interrupt"}}) + "\n"); p.stdin.flush()
time.sleep(5); p.stdin.close()
try: rc = p.wait(30)
except subprocess.TimeoutExpired: p.kill(); rc = "timeout"
time.sleep(1); mp.kill()
print("cli_exit=", rc)
for l in out:
    try: d = json.loads(l)
    except Exception: print("  [texte]", l.strip()[:200]); continue
    t = d.get("type"); st = d.get("subtype", "")
    extra = ""
    if t == "control_response": extra = json.dumps(d.get("response", {}))[:120]
    if t == "result": extra = f"is_error={d.get('is_error')} stop_reason={d.get('stop_reason')}"
    if t == "system" and st == "init": continue
    print("  ", t, st, extra)
print("--- requêtes au faux serveur :"); print(open(log).read().rstrip())
print("--- hooks Interrupt reçus :")
for l in open(f"{D}/logs/hook-{tag}.jsonl"):
    if l.strip():
        d = json.loads(l); [d.pop(k, None) for k in ("session_id", "transcript_path", "cwd")]; print("  ", json.dumps(d, ensure_ascii=False)[:400])
