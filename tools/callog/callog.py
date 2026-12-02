#!/usr/bin/env python3
"""callog: record every model call (prompt, output, timing, model, role) with secrets redacted.

Two ways to use it:

1. Wrap any command-line model call. Output, errors and the exit code pass through unchanged,
   so anything that parses the output (a launcher, a script) keeps working.

     callog --role build --model <model id> -- <cli> <its flags> "<prompt>"
     echo "<prompt>" | callog --role review --model <model id> -- <cli> <flags that read stdin>

2. From Python, for SDK calls that have no command line:

     from callog import log_call
     log_call(role="classifier", model="<model id>", prompt=request, output=response)

Each call becomes a folder under the log dir (default ./logs/calls, or $CALLOG_DIR):
  <UTC time>_<role>_<model>_<id>/meta.json, prompt.txt, stdout.txt, stderr.txt
plus one line in index.jsonl. The prompt and the start time are written before the call
runs, and output is written as it arrives, so a call that is killed still leaves a record.
Files are owner-only (0600, folders 0700).

  callog export [--log-dir D] > transcript.md   # every call, oldest first, as one file

Redaction: values of environment variables (and of a .env file in the working directory)
whose names look like keys, tokens, secrets or passwords, plus common key shapes, are
replaced with [REDACTED] before anything is written, and again on export.
callog itself never prints a secret.
"""
import argparse, datetime, json, os, re, signal, subprocess, sys, threading, time, uuid

SECRET_NAME = re.compile(r"(KEY|TOKEN|SECRET|PASSWORD|PASSWD|CREDENTIAL|AUTH|COOKIE|SESSION)", re.I)
# A value that looks like a secret: 8+ characters, at least one letter, no spaces or quotes.
_VAL = r"(?=[^\s\"'`,;&}]*[A-Za-z])[^\s\"'`,;&}]{8,}"
_NAME = r"[A-Za-z0-9_.\-]*(?:api[_-]?key|apikey|secret|token|passw(?:or)?d|pwd|credential|private[_-]?key|access[_-]?key|session|cookie|authorization|auth[_-]?token)[A-Za-z0-9_.\-]*"
PATTERNS = [
    # Whole shapes, no name needed
    r"-----BEGIN [A-Z ]*PRIVATE KEY-----[\s\S]*?-----END [A-Z ]*PRIVATE KEY-----",
    r"\bsk-[A-Za-z0-9_\-]{16,}",                       # sk- style API keys
    r"\bAKIA[0-9A-Z]{16}\b",                            # cloud access key ids
    r"\b(?:ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9]{30,}",       # code-host tokens
    r"\bgithub_pat_[A-Za-z0-9_]{40,}",
    r"\bAIza[0-9A-Za-z_\-]{35}",
    r"\bxox[abprs]-[A-Za-z0-9\-]{10,}",                  # chat-app tokens
    r"\beyJ[A-Za-z0-9_\-]{8,}\.[A-Za-z0-9_\-]{8,}\.[A-Za-z0-9_\-]{8,}",  # JWTs
    # Prefix kept, value replaced
    r"(?i)(\bbearer\s+)[A-Za-z0-9._~+/=\-]{12,}",
    r"(?i)(\bbasic\s+)[A-Za-z0-9+/=]{12,}",
    r"(?im)(^\s*(?:set-)?cookie\s*:\s*).+$",              # Cookie and Set-Cookie headers
    r"(?i)(\b(?:x-)?api-key\s*:\s*)\S+",                # api-key headers
    r"(?i)(://[^/\s:@]+:)[^@\s/]+(?=@)",                 # passwords inside URLs
    r"(?i)([?&#](?:" + _NAME + r"|key|sig|signature|code)=)[^&#\s\"']+",  # keys in URL query strings
    r"(?i)(\b" + _NAME + r"[\"']?\s*[:=]\s*[\"']?)" + _VAL,  # name=value, name: value, "name": "value", .env lines
]

def _secret_values():
    vals = set()
    pairs = list(os.environ.items())
    for envfile in (os.path.join(os.getcwd(), ".env"),):
        try:
            for line in open(envfile, encoding="utf-8"):
                if "=" in line and not line.lstrip().startswith("#"):
                    k, v = line.split("=", 1)
                    pairs.append((k.strip().removeprefix("export ").strip(), v.strip().strip("\"'")))
        except OSError:
            pass
    for k, v in pairs:
        if SECRET_NAME.search(k) and v and len(v) >= 8:
            vals.add(v)
    return sorted(vals, key=len, reverse=True)


_VALUES = None


def redact(text):
    global _VALUES
    if not text:
        return text
    if _VALUES is None:
        _VALUES = _secret_values()
    for v in _VALUES:
        text = text.replace(v, "[REDACTED]")
    for p in PATTERNS:
        if re.compile(p).groups:
            text = re.sub(p, lambda m: m.group(1) + "[REDACTED]", text)
        else:
            text = re.sub(p, "[REDACTED]", text)
    return text


def _now():
    return datetime.datetime.now(datetime.timezone.utc)


def _slug(s):
    return re.sub(r"[^A-Za-z0-9.\-]+", "-", s or "none").strip("-")[:40] or "none"


def _log_dir(d=None):
    d = d or os.environ.get("CALLOG_DIR") or os.path.join(os.getcwd(), "logs", "calls")
    os.makedirs(d, mode=0o700, exist_ok=True)
    return d


def _new_call(role, model, log_dir):
    t = _now()
    cid = uuid.uuid4().hex[:8]
    folder = os.path.join(_log_dir(log_dir), f"{t.strftime('%Y%m%dT%H%M%SZ')}_{_slug(role)}_{_slug(model)}_{cid}")
    os.makedirs(folder, mode=0o700)
    return t, cid, folder


def _private(path, mode="w"):
    # Owner-only files: records hold full prompts and outputs.
    return os.fdopen(os.open(path, os.O_WRONLY | os.O_CREAT | os.O_NOFOLLOW | (os.O_APPEND if mode == "a" else os.O_TRUNC), 0o600),
                     mode, encoding="utf-8")


def _write(path, text):
    with _private(path) as f:
        f.write(redact(text or ""))


def _finish(folder, meta, log_dir):
    _write(os.path.join(folder, "meta.json"), json.dumps(meta, indent=2))
    with _private(os.path.join(_log_dir(log_dir), "index.jsonl"), "a") as f:
        f.write(redact(json.dumps(dict(meta, folder=os.path.basename(folder)))) + "\n")


def log_call(role, model, prompt, output, *, error=None, seconds=None, extra=None, log_dir=None):
    """Record one in-process call (for SDKs). Never raises: logging must not break the work."""
    try:
        t, cid, folder = _new_call(role, model, log_dir)
        _write(os.path.join(folder, "prompt.txt"), prompt if isinstance(prompt, str) else json.dumps(prompt, indent=2, default=str))
        _write(os.path.join(folder, "stdout.txt"), output if isinstance(output, str) else json.dumps(output, indent=2, default=str))
        if error:
            _write(os.path.join(folder, "stderr.txt"), str(error))
        _finish(folder, {"id": cid, "started_at": t.isoformat(), "role": role, "model": model,
                         "kind": "sdk", "seconds": seconds, "outcome": "error" if error else "ok",
                         **(extra or {})}, log_dir)
    except Exception:
        pass


def _tee(src, dst, path):
    # Line by line, so output reaches the caller as it arrives. A private key block spans lines,
    # so everything between its BEGIN and END lines is dropped here rather than by a pattern.
    in_key = False
    with _private(path) as f:
        for line in iter(src.readline, b""):
            dst.buffer.write(line)
            dst.flush()
            text = line.decode("utf-8", "replace")
            if not in_key and re.search(r"-----BEGIN [A-Z ]*PRIVATE KEY-----", text):
                in_key = True
                f.write(redact(text[:text.index("-----BEGIN")]) + "[REDACTED PRIVATE KEY]\n")
            if in_key:
                m = re.search(r"-----END [A-Z ]*PRIVATE KEY-----", text)
                if m:
                    in_key = False
                    rest = text[m.end():]
                    if rest.strip():
                        f.write(redact(rest))
                continue
            f.write(redact(text))
            f.flush()


def _stdin_has_data():
    """True for piped or redirected input that is ready to read. An idle inherited pipe
    (common under agents and CI) is not read, so the wrapper never hangs on it; pass
    --stdin to always read stdin."""
    import select, stat
    try:
        mode = os.fstat(sys.stdin.fileno()).st_mode
    except (OSError, ValueError):
        return False
    if stat.S_ISREG(mode):
        return True
    if stat.S_ISFIFO(mode) or stat.S_ISSOCK(mode):
        return bool(select.select([sys.stdin], [], [], 0.5)[0])
    return False


def wrap(a, cmd):
    t, cid, folder = _new_call(a.role, a.model, a.log_dir)
    stdin_data = None
    if a.stdin or _stdin_has_data():
        try:
            stdin_data = sys.stdin.buffer.read()
        except (OSError, ValueError):
            stdin_data = None
    prompt = "\n".join(["# argv", json.dumps([redact(c) for c in cmd], indent=1)] +
                       (["", "# stdin", stdin_data.decode("utf-8", "replace")] if stdin_data else []))
    _write(os.path.join(folder, "prompt.txt"), prompt)
    meta = {"id": cid, "started_at": t.isoformat(), "role": a.role, "model": a.model, "kind": "cli",
            "runner": cmd[0], "cwd": os.getcwd(), "outcome": "running"}
    _write(os.path.join(folder, "meta.json"), json.dumps(meta, indent=2))
    t0 = time.time()
    try:
        p = subprocess.Popen(cmd, stdin=subprocess.PIPE if stdin_data else subprocess.DEVNULL,
                             stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    except FileNotFoundError:
        meta.update(outcome=f"runner not found: {cmd[0]}", seconds=0)
        _finish(folder, meta, a.log_dir)
        print(f"callog: runner not found: {cmd[0]}", file=sys.stderr)
        return 127

    def stop(signum, _frame):
        p.terminate()
        meta.update(outcome=f"signal {signum}", seconds=round(time.time() - t0, 1))
        _finish(folder, meta, a.log_dir)
        sys.exit(128 + signum)
    signal.signal(signal.SIGTERM, stop)
    signal.signal(signal.SIGINT, stop)

    threads = [threading.Thread(target=_tee, args=(p.stdout, sys.stdout, os.path.join(folder, "stdout.txt"))),
               threading.Thread(target=_tee, args=(p.stderr, sys.stderr, os.path.join(folder, "stderr.txt")))]
    for th in threads:
        th.start()
    if stdin_data:
        try:
            p.stdin.write(stdin_data)
            p.stdin.close()
        except BrokenPipeError:
            pass
    try:
        rc = p.wait(timeout=a.timeout)
        outcome = "ok" if rc == 0 else f"exit {rc}"
    except subprocess.TimeoutExpired:
        p.kill()
        rc, outcome = 124, f"killed at {a.timeout}s"
    for th in threads:
        th.join(timeout=10)
    meta.update(outcome=outcome, exit_code=rc, seconds=round(time.time() - t0, 1))
    _finish(folder, meta, a.log_dir)
    return rc


def export(a):
    d = _log_dir(a.log_dir)
    out = ["# Model call transcript", ""]
    for name in sorted(n for n in os.listdir(d)
                       if os.path.isdir(os.path.join(d, n)) and not os.path.islink(os.path.join(d, n))):
        def rd(f):
            try:
                p = os.path.join(d, name, f)
                return "" if os.path.islink(p) else open(p, encoding="utf-8").read()
            except OSError:
                return ""
        try:
            m = json.loads(rd("meta.json") or "{}")
        except ValueError:
            m = {}
        out += [f"## {m.get('started_at', name)} | role {m.get('role')} | model {m.get('model')} | "
                f"{m.get('outcome')} | {m.get('seconds')}s", "",
                "### Prompt", "```", rd("prompt.txt").rstrip(), "```", "",
                "### Output", "```", rd("stdout.txt").rstrip(), "```", ""]
        if rd("stderr.txt").strip():
            out += ["### Errors", "```", rd("stderr.txt").rstrip(), "```", ""]
    sys.stdout.write(redact("\n".join(out)) + "\n")


def init(a):
    """Start logging in this folder: the log folder, and a decision trail to fill in at hand-in."""
    d = _log_dir(a.log_dir)
    trail = os.path.join(os.getcwd(), "decision-trail.md")
    tmpl = os.path.join(os.path.dirname(os.path.realpath(__file__)), "DECISION-TRAIL.md")
    if not os.path.lexists(trail) and os.path.exists(tmpl):
        fd = os.open(trail, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o644)
        with open(tmpl, encoding="utf-8") as src, os.fdopen(fd, "w", encoding="utf-8") as dst:
            dst.write(src.read())
    print(f"logging to {d}")
    print("wrap each model call:  callog --role <role> --model <model id> [--timeout <s>] -- <command ...>")
    print("hand-in transcript:    callog export > transcript.md")
    if os.path.exists(trail):
        print(f"decision trail:        {trail}")


def main():
    argv = sys.argv[1:]
    if argv[:1] == ["init"]:
        ap = argparse.ArgumentParser(prog="callog init")
        ap.add_argument("--log-dir")
        return init(ap.parse_args(argv[1:]))
    if argv[:1] == ["export"]:
        ap = argparse.ArgumentParser(prog="callog.py export")
        ap.add_argument("--log-dir")
        return export(ap.parse_args(argv[1:]))
    if "--" not in argv:
        sys.exit("usage: callog init | callog --role R --model M [--log-dir D] [--timeout S] [--stdin] -- <command ...> | callog export")
    i = argv.index("--")
    ap = argparse.ArgumentParser(prog="callog.py")
    ap.add_argument("--role", required=True)
    ap.add_argument("--model", default="")
    ap.add_argument("--log-dir")
    ap.add_argument("--stdin", action="store_true", help="always read stdin and pass it to the command")
    ap.add_argument("--timeout", type=float, help="kill the call after this many seconds (set below any outer limit)")
    a = ap.parse_args(argv[:i])
    sys.exit(wrap(a, argv[i + 1:]))


if __name__ == "__main__":
    main()
