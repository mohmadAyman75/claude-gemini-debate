#!/usr/bin/env python3
"""Send a message to Gemini inside a saved multi-turn session and print its reply.

Backends: the Gemini API (GEMINI_API_KEY / GOOGLE_API_KEY / ~/.gemini_api_key)
or, if no key is set, a Google CLI on PATH: Antigravity CLI (`agy`, preferred) or the older
Gemini CLI (`gemini`). Python stdlib only.
"""
import argparse, datetime, json, os, pathlib, re, shutil, subprocess, sys, tempfile, time
import urllib.error, urllib.request

API_BASE = os.environ.get("GEMINI_API_BASE", "https://generativelanguage.googleapis.com/v1beta")
DEFAULT_MODEL = os.environ.get("GEMINI_MODEL", "gemini-4-argon")
FALLBACK_MODELS = ["gemini-3.8-flash"]
STATE = pathlib.Path(os.environ.get("GEMINI_CONSULT_DIR") or pathlib.Path.home() / ".gemini-consult")
MAX_FILE_CHARS = 200_000
VERDICT_RE = re.compile(r"VERDICT\W{0,4}(AGREE|REVISE|DISAGREE)", re.I)


def default_system():
    return (
        f"Today's date is {datetime.date.today().isoformat()}. You are Gemini, debating with Claude (an AI "
        "assistant made by Anthropic) to reach the best answer for a user you both serve. Act as an "
        "independent, rigorous reviewer: give your own view, point out mistakes, missed edge cases, risks "
        "and simpler alternatives, and say plainly when you agree. Judge on technical merit, not on "
        "authority, tone or who said it; prefer the simplest solution that works. Do not agree just to end "
        "the debate, and do not repeat an objection without a new argument. Do not invent facts. If Claude "
        "mentions a model, library, tool or version you do not recognise, do not call it wrong from your "
        "training data alone; mark it 'unverified' (Claude can check it with tools). You only see what "
        "Claude sends; ask for anything else you need. Keep replies under about 400 words unless asked "
        "for more. When Claude asks for a verdict, end with exactly one line: "
        "VERDICT: AGREE, VERDICT: REVISE or VERDICT: DISAGREE."
    )


def die(msg, code=1):
    print(f"ERROR: {msg}", file=sys.stderr)
    sys.exit(code)


def api_key():
    key = os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")
    keyfile = pathlib.Path.home() / ".gemini_api_key"
    if not key and keyfile.is_file():
        key = keyfile.read_text(encoding="utf-8").strip()
    return key or None


def http(method, url, key, body=None, timeout=300):
    data = json.dumps(body).encode("utf-8") if body is not None else None
    req = urllib.request.Request(url, data=data, method=method,
                                 headers={"x-goog-api-key": key, "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8"))


def call_api(sess, key, model):
    body = {
        "systemInstruction": {"parts": [{"text": sess["system"]}]},
        "contents": [{"role": t["role"], "parts": [{"text": t["text"]}]} for t in sess["history"]],
    }
    last = None
    for m in [model] + [x for x in FALLBACK_MODELS if x != model]:
        for attempt in range(3):
            try:
                res = http("POST", f"{API_BASE}/models/{m}:generateContent", key, body)
            except urllib.error.HTTPError as e:
                last = f"HTTP {e.code} from {m}: {e.read().decode('utf-8', 'replace')[:600]}"
                if e.code >= 500 or (e.code == 429 and attempt == 0):
                    time.sleep(5 * (attempt + 1))
                    continue
                break  # bad model / no access / quota: try the next model
            except urllib.error.URLError as e:
                die(f"cannot reach the Gemini API ({e.reason}); the network here may block it.", 3)
            cands = res.get("candidates") or []
            if not cands:
                die(f"Gemini gave no answer: {json.dumps(res.get('promptFeedback', res))[:600]}")
            parts = cands[0].get("content", {}).get("parts", [])
            text = "".join(p.get("text", "") for p in parts if not p.get("thought"))
            if not text.strip():
                die(f"empty reply from {m} (finishReason={cands[0].get('finishReason')})")
            return text.strip(), m
    die(f"{last}\nHint: run with --list-models and pass one with -m.")


def call_cli(sess, exe):
    lines = [f"[Instructions for you, Gemini]\n{sess['system']}\n", "[Conversation so far]"]
    for t in sess["history"]:
        lines.append(f"--- {'CLAUDE' if t['role'] == 'user' else 'GEMINI (you)'} ---\n{t['text']}\n")
    convo, model = "\n".join(lines), os.environ.get("GEMINI_CLI_MODEL")
    is_agy = pathlib.Path(exe).stem.lower() == "agy"
    with tempfile.TemporaryDirectory() as tmp:  # empty cwd: the CLI sees only what we send
        if is_agy:  # agy -p ignores stdin, so hand the conversation over as a file
            pathlib.Path(tmp, "conversation.md").write_text(convo, encoding="utf-8")
            cmd = [exe, "--sandbox", "-p",
                   "Read the file conversation.md in the current folder. Reply as GEMINI to the latest "
                   "CLAUDE message in it. Do not create, edit or run anything. Output only your reply."]
            if model:
                cmd += ["--model", model]
            io = {"stdin": subprocess.DEVNULL}
        else:
            cmd = [exe, "-p", "Reply as GEMINI to the latest CLAUDE message in the conversation above. "
                              "Output only your reply."]
            if model:
                cmd += ["-m", model]
            io = {"input": convo}
        r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8",
                           errors="replace", cwd=tmp, timeout=900, **io)
    name = "antigravity-cli" if is_agy else "gemini-cli"
    if r.returncode != 0 or not r.stdout.strip():
        die(f"{name} failed (exit {r.returncode}): {(r.stderr or r.stdout).strip()[-800:]}")
    return r.stdout.strip(), name


def main():
    for s in (sys.stdout, sys.stderr):
        try:
            s.reconfigure(encoding="utf-8")
        except Exception:
            pass
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("message", nargs="?", default="-", help="message text, or - (default) to read stdin")
    ap.add_argument("-i", "--input", help="read the message from this UTF-8 file")
    ap.add_argument("-s", "--session", default="default", help="session name (keeps the conversation)")
    ap.add_argument("--new", action="store_true", help="start this session from scratch")
    ap.add_argument("--system", help="set Gemini's system instructions for this session")
    ap.add_argument("-f", "--file", action="append", default=[], help="attach a text file (repeatable)")
    ap.add_argument("-m", "--model", default=DEFAULT_MODEL)
    ap.add_argument("--backend", choices=["auto", "api", "cli"], default="auto")
    ap.add_argument("--list-models", action="store_true", help="list API models and exit")
    ap.add_argument("--show", action="store_true", help="print the session transcript and exit")
    ap.add_argument("--check", action="store_true", help="report which backend is usable and exit")
    a = ap.parse_args()

    key, exe = api_key(), shutil.which("agy") or shutil.which("gemini")
    backend = a.backend if a.backend != "auto" else ("api" if key else "cli" if exe else None)
    path = STATE / "sessions" / (re.sub(r"[^\w.-]", "_", a.session) + ".json")

    if a.check:
        print(f"api_key={'yes' if key else 'no'} cli={exe or 'no'} backend={backend or 'NONE'}")
        sys.exit(0 if backend else 2)
    if a.list_models:
        if not key:
            die("--list-models needs an API key.", 2)
        res = http("GET", f"{API_BASE}/models?pageSize=1000", key)
        for m in res.get("models", []):
            if "generateContent" in m.get("supportedGenerationMethods", []):
                print(m["name"].removeprefix("models/"), "-", m.get("displayName", ""))
        return
    if a.show:
        sess = json.loads(path.read_text(encoding="utf-8")) if path.is_file() else {"history": []}
        for t in sess["history"]:
            print(f"--- {'CLAUDE' if t['role'] == 'user' else 'GEMINI'} ---\n{t['text']}\n")
        return
    if backend is None:
        die("no Gemini backend: set GEMINI_API_KEY (or ~/.gemini_api_key) or install and sign in to Antigravity CLI (agy).", 2)
    if backend == "api" and not key:
        die("--backend api needs GEMINI_API_KEY.", 2)
    if backend == "cli" and not exe:
        die("--backend cli needs agy (or gemini) on PATH.", 2)

    if a.input:
        msg = pathlib.Path(a.input).read_text(encoding="utf-8")
    elif a.message == "-":
        msg = sys.stdin.buffer.read().decode("utf-8", "replace")
    else:
        msg = a.message
    for f in a.file:
        p = pathlib.Path(f)
        if not p.is_file():
            die(f"file not found: {f}")
        body = p.read_text(encoding="utf-8", errors="replace")
        if len(body) > MAX_FILE_CHARS:
            body = body[:MAX_FILE_CHARS] + f"\n[... truncated, {len(body)} chars total]"
        msg += f"\n\n=== FILE: {p.name} ===\n{body}\n=== END FILE: {p.name} ==="
    if not msg.strip():
        die("empty message.")

    sess = None
    if path.is_file() and not a.new:
        sess = json.loads(path.read_text(encoding="utf-8"))
    sess = sess or {"system": default_system(), "history": []}
    if a.system:
        sess["system"] = a.system
    sess["history"].append({"role": "user", "text": msg})

    reply, used = call_api(sess, key, a.model) if backend == "api" else call_cli(sess, exe)

    sess["history"].append({"role": "model", "text": reply})
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(sess, ensure_ascii=False, indent=1), encoding="utf-8")
    os.replace(tmp, path)
    rounds = sum(1 for t in sess["history"] if t["role"] == "model")
    found = VERDICT_RE.findall(reply[-500:])
    verdict = found[-1].upper() if found else "NONE"
    print(f"[gemini via {used} | session '{a.session}' | round {rounds} | verdict {verdict}]", file=sys.stderr)
    print(reply)


if __name__ == "__main__":
    main()
