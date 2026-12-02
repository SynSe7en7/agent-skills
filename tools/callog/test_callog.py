"""Redaction and pass-through tests for callog, using made-up secrets only.
Run: python3 test_callog.py   (exit 0 = all pass)"""
import json, os, secrets, subprocess, sys, tempfile, string

HERE = os.path.dirname(os.path.abspath(__file__))
CALLOG = os.path.join(HERE, "callog.py")


def rand(n, alphabet=string.ascii_letters + string.digits):
    return "".join(secrets.choice(alphabet) for _ in range(n))


def main():
    work = tempfile.mkdtemp(prefix="callog-test-")
    logs = os.path.join(work, "logs")
    env_secret = rand(32)
    dotenv_secret = rand(28)
    planted = {
        "sk key": "sk-" + rand(40),
        "cloud key id": "AKIA" + rand(16, string.ascii_uppercase + string.digits),
        "code-host token": "ghp_" + rand(36),
        "JWT": "eyJ" + rand(20) + "." + rand(30) + "." + rand(25),
        "bearer": rand(40),
        "cookie": rand(30),
        "set-cookie": rand(30),
        "url query key": rand(24),
        "url password": rand(16),
        "dotenv line": rand(30),
        "json field": rand(26),
        "yaml field": rand(22),
        "api-key header": rand(32),
        "env var value": env_secret,
        ".env file value": dotenv_secret,
        "private key body": rand(64),
    }
    text = "\n".join([
        f"key one {planted['sk key']}",
        f"aws {planted['cloud key id']}",
        f"gh {planted['code-host token']}",
        f"jwt {planted['JWT']}",
        f"Authorization: Bearer {planted['bearer']}",
        f"Cookie: sid={planted['cookie']}; theme=dark",
        f"Set-Cookie: session={planted['set-cookie']}; HttpOnly",
        f"GET https://api.example.org/v1/items?api_key={planted['url query key']}&page=2",
        f"db postgres://admin:{planted['url password']}@db.example.org:5432/app",
        f"STRIPE_SECRET_KEY={planted['dotenv line']}",
        f'{{"client_secret": "{planted["json field"]}", "input_tokens": 23276}}',
        f"password: {planted['yaml field']}",
        f"x-api-key: {planted['api-key header']}",
        f"echo of env {env_secret}",
        f"echo of dotenv {dotenv_secret}",
        f"prefix {planted['sk key']} -----BEGIN RSA PRIVATE KEY-----\n{planted['private key body']}\n-----END RSA PRIVATE KEY----- tail {planted['cloud key id']}",
        "keep: input_tokens=23276 total=99 model=some-model-v2",
    ])
    with open(os.path.join(work, ".env"), "w") as f:
        f.write(f"# test\nEXPORT_ME=plain\nexport SERVICE_TOKEN=\"{dotenv_secret}\"\n")
    src = os.path.join(work, "out.txt")
    with open(src, "w") as f:
        f.write(text)
    env = dict(os.environ, DUMMY_API_KEY=env_secret)
    r = subprocess.run([sys.executable, CALLOG, "--role", "test", "--model", "m", "--log-dir", logs, "--",
                        sys.executable, "-c", f"import sys;print(open({src!r}).read());print('err line', file=sys.stderr);sys.exit(4)",
                        "--prompt-arg", planted["sk key"], 'quoted "' + env_secret + '"'],
                       cwd=work, env=env, capture_output=True, text=True, timeout=60)
    fails = []
    if r.returncode != 4:
        fails.append(f"exit code not passed through: {r.returncode}")
    if text not in r.stdout:
        fails.append("stdout not passed through unchanged")
    exp = subprocess.run([sys.executable, CALLOG, "export", "--log-dir", logs], cwd=work, env=env,
                         capture_output=True, text=True, timeout=60).stdout
    on_disk = ""
    for root, _, files in os.walk(logs):
        for fn in files:
            p = os.path.join(root, fn)
            on_disk += open(p).read()
            if os.stat(p).st_mode & 0o077:
                fails.append(f"{fn} is readable by others")
    for name, value in planted.items():
        for where, blob in (("logs", on_disk), ("export", exp)):
            if value in blob:
                fails.append(f"{name} leaked into {where}")
    for keep in ("input_tokens=23276", "model=some-model-v2", "page=2", "err line"):
        if keep not in on_disk:
            fails.append(f"over-redacted or lost: {keep}")
    print(f"{len(planted)} planted secret shapes, logs and export checked")
    for f_ in fails:
        print("FAIL", f_)
    print("PASS" if not fails else f"{len(fails)} failures")
    return 0 if not fails else 1


if __name__ == "__main__":
    sys.exit(main())
