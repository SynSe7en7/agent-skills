# callog: keep a record of every model call

`callog` records each model call (the prompt, the output, errors, time taken, role and model) in a folder per call, with keys, tokens, cookies and passwords redacted before anything is written. It works with any command-line model, and from Python for SDK calls. Python 3.9+, no dependencies.

## Start in a fresh folder

```bash
callog init
```

This creates `logs/calls/` (owner-only) and a `decision-trail.md` to fill in at hand-in, and prints the two commands below. `install.sh` puts `callog` on the path (`~/.local/bin/callog`, code in `~/.local/share/callog/`).

## Wrap a command-line call

```bash
callog --role build --model <model id> --timeout 590 -- <cli> <its flags> "<prompt>"
```

- Output, errors and the exit code pass through unchanged, so a launcher that parses the output keeps working.
- `--timeout` kills the call itself and still writes the record. Set it below any outer limit, because an outer kill can't be caught.
- Piped input is recorded and passed on when it is ready to read; `--stdin` forces reading it.
- Records go to `./logs/calls`, `$CALLOG_DIR`, or `--log-dir`.

In a launcher that takes a command array, put the wrapper first and keep the placeholders:

```json
"command": ["callog", "--role", "build", "--model", "{model}", "--timeout", "590", "--", "<cli>", "-p", "{prompt}", "--model", "{model}"]
```

## From Python (SDK calls)

```python
import os, sys
sys.path.insert(0, os.path.expanduser("~/.local/share/callog"))
from callog import log_call
log_call("classifier", "<model id>", prompt=request, output=response, seconds=0.4)
```

`log_call` never raises, so logging can't break the work.

## One transcript for hand-in

```bash
callog export > transcript.md
```

## Records

```
logs/calls/
  index.jsonl                                  one line per call: time, role, model, outcome, seconds
  <UTC time>_<role>_<model>_<id>/
    meta.json  prompt.txt  stdout.txt  stderr.txt
```

The prompt and start time are written before the call runs and output is written as it arrives, so a call that is killed still leaves a record.

## Redaction

Replaced with `[REDACTED]` before writing, and again on export:
- values of environment variables, and of a `.env` file in the working folder, whose names contain KEY, TOKEN, SECRET, PASSWORD, CREDENTIAL, AUTH, COOKIE or SESSION (8+ characters)
- key shapes: `sk-...`, cloud access key ids, code-host tokens, JWTs, private key blocks
- bearer and basic auth, `Cookie` and `Set-Cookie` headers, `api-key` headers, passwords inside URLs, keys in URL query strings
- `name=value`, `name: value` and `"name": "value"` where the name looks like a key, secret, token, password, session or cookie (values with at least one letter, so token counts stay readable)

`python3 test_callog.py` plants 16 made-up secrets of these shapes and checks that none reach the logs or the export, that files are owner-only, and that output and exit codes pass through. Redaction catches known shapes, not every secret: check a sample before sharing logs.
