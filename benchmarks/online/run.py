import argparse, csv, http.client, json, math, os, re, select, subprocess as sp, sys, tempfile, time
from pathlib import Path
from contextlib import contextmanager

root = Path(__file__).resolve().parent
repo = root.parents[1]
p = argparse.ArgumentParser()
p.add_argument(
    "--suite", choices=["mixed", "large", "filter", "recovery"], default="large"
)
mode = p.add_mutually_exclusive_group()
mode.add_argument("--live", action="store_true")
mode.add_argument("--smoke", action="store_true")
p.add_argument("--current", action="store_true")
p.add_argument("--rounds", type=int, choices=[1, 2, 3], default=1)
p.add_argument("--limit", type=int)
p.add_argument("--model", default="gpt-6.3-astra")
p.add_argument("--budget", type=float)
p.add_argument(
    "--rates", type=float, nargs=4, metavar=("INPUT", "OUTPUT", "HIT", "WRITE")
)
args = p.parse_args()
model = args.model
key = os.environ.pop("OPENAI_API_KEY", "")
if args.live and (
    not key
    or not args.rates
    or not args.budget
    or not all(math.isfinite(x) and x > 0 for x in [*args.rates, args.budget])
):
    p.error(
        "Live mode requires OPENAI_API_KEY, positive --budget and --rates per million tokens"
    )
if args.current and args.suite == "filter":
    p.error("filter compares two historical revisions")
base = root.parent / "repeatability"
sys.path.insert(0, str(base / "large" if args.suite == "large" else base))
from tasks import dataset, domains

tasks = dataset()[: 12 if args.suite == "large" else 30]
groups = dict(mixed="ABCDE", large="CDE", filter="OF", recovery="CD")[args.suite]
if args.suite == "recovery":
    if not args.current or args.smoke:
        p.error("recovery requires --current and a real model or dry run")
    from tasks import case

    plans = json.loads((root.parent / "replay" / "plans.json").read_text())
    tasks = []
    for i, t in enumerate([0, 2, 0, 1, 2, 3, 4, 5]):
        lap, _, prompt, data, y = case(t, 1)
        if i >= 2:
            for row in next(iter(data.values())):
                row.append("batch")
        tasks.append((lap, t, prompt, data, y))
n = args.limit if args.limit is not None else len(tasks)
if not 1 <= n <= len(tasks):
    p.error("limit out of range")
if args.smoke:
    n = 1
print(
    args.suite, groups, n * len(groups) * args.rounds, "sessions, up to 10 calls each"
)
if not args.live and not args.smoke:
    sys.exit(0)
prices = args.rates or [0] * 4
spent = 0
(root / "runs").mkdir(exist_ok=True)
out = Path(tempfile.mkdtemp(dir=root / "runs"))
print(out, flush=True)
(out / "config.json").write_text(json.dumps(vars(args)))
versions = {
    "O": "488b420d5abfc2d155c7af458e750dfc169deb45",
    "F": "1a4727750114c41a5911ce535499d016b9e62e98",
}


@contextmanager
def sandbox(version):
    env = dict(os.environ, COPYFILE_DISABLE="1")

    def docker(*a, **kw):
        return sp.check_output(["docker", *a], env=env, timeout=120, **kw)

    cid = (
        docker(
            *[
                "run",
                "--rm",
                "-d",
                "--pull=never",
                "--network",
                "none",
                "--read-only",
                "--cap-drop",
                "ALL",
                "--security-opt",
                "no-new-privileges",
                "--user",
                "1000:1000",
                "--pids-limit",
                "96",
                "--cpus",
                "1",
                "--memory",
                "1200m",
                "--tmpfs",
                "/lab:rw,exec,size=420m,uid=1000,gid=1000",
                "--tmpfs",
                "/tmp:rw,size=80m",
                "-e",
                "HOME=/lab/home",
                "-e",
                "PI_OFFLINE=1",
                "-e",
                "PI_CODING_AGENT_DIR=/lab/pi",
                "-w",
                "/lab",
                "node:24-alpine",
                "sleep",
                "3600",
            ]
        )
        .decode()
        .strip()
    )
    try:

        def upload(directory, files, dest="/lab"):
            with tempfile.TemporaryFile() as f:
                sp.run(
                    ["tar", "-cf", "-", *files],
                    cwd=directory,
                    env=env,
                    stdout=f,
                    check=True,
                )
                f.seek(0)
                docker("exec", "-i", cid, "tar", "-xf", "-", "-C", dest, stdin=f)

        docker("exec", cid, "mkdir", "home", "pi", "plugin")
        upload(root, ["node_modules", "relay.cjs"])
        upload(base, ["sources.ts"])
        files = ["lib", "loop", "pi", "package.json", "cli.mjs"]
        if version:
            archive = sp.check_output(["git", "archive", version, *files], cwd=repo)
            docker("exec", "-i", cid, "tar", "-xf", "-", "-C", "plugin", input=archive)
        upload(repo, ["node_modules"] + ([] if version else files), "/lab/plugin")
        yield cid
    finally:
        docker("rm", "-f", cid)


def exe(*cmd, data=None):
    return sp.check_output(
        ["docker", "exec", "-i", cid, *cmd], text=True, input=data, timeout=12
    )


def write(path, data):
    exe(
        "sh",
        "-c",
        'cat > "$1"',
        "_",
        path,
        data=data if type(data) == str else json.dumps(data),
    )


def api(q):
    names = sorted(x["function"]["name"] for x in q["tools"])
    if names != sorted(allowed):
        raise RuntimeError(names)
    if q["model"] != model:
        raise RuntimeError("Unexpected model")
    items = []
    for msg in q["messages"]:
        role = msg["role"]
        if role == "tool":
            items.append(
                dict(
                    type="function_call_output",
                    call_id=msg["tool_call_id"],
                    output=msg["content"]
                    if isinstance(msg["content"], str)
                    else json.dumps(msg["content"]),
                )
            )
        else:
            if msg.get("content"):
                content = msg["content"]
                if isinstance(content, list):
                    content = "".join(c.get("text", "") for c in content)
                items.append(dict(role=role, content=content))
            for call in msg.get("tool_calls", []):
                items.append(
                    dict(
                        type="function_call",
                        call_id=call["id"],
                        name=call["function"]["name"],
                        arguments=call["function"]["arguments"],
                    )
                )
    req = dict(
        model=model,
        input=items,
        tools=[
            dict(
                type="function",
                name=x["function"]["name"],
                description=x["function"]["description"],
                parameters=x["function"]["parameters"],
                strict=False,
            )
            for x in q["tools"]
        ],
        max_output_tokens=1100,
        reasoning={"effort": "low"},
        store=False,
    )
    body = json.dumps(req, ensure_ascii=False).encode()

    global spent
    if len(body) >= 35000:
        raise RuntimeError("request exceeds protocol size")
    if args.smoke:
        if any(m["role"] == "tool" for m in q["messages"]):
            return dict(role="assistant", content="模拟完成"), {}
        tool = "codemode" if arm in "AB" else "sales" if arm == "C" else "memory_save"
        params = {
            "sales": {},
            "codemode": {"code": "console.log(7)"},
            "memory_save": dict(
                names=["sales", "returns_feed"],
                label="rows",
                code="console.log(data.sales.length)",
            ),
        }[tool]
        return dict(
            role="assistant",
            tool_calls=[
                dict(
                    id="call_demo",
                    type="function",
                    function=dict(name=tool, arguments=json.dumps(params)),
                )
            ],
        ), {}
    reserve = ((len(body) + 1024) * max(prices) + 1100 * prices[1]) / 1e6
    if spent + reserve > args.budget:
        raise RuntimeError("Estimated budget exhausted before request")
    from urllib.request import getproxies
    from urllib.parse import urlsplit

    proxy = getproxies().get("https")
    if proxy:
        addr = urlsplit(proxy)
        if addr.scheme != "http" or not addr.hostname:
            raise RuntimeError("Expected HTTP CONNECT proxy")
        c = http.client.HTTPSConnection(addr.hostname, addr.port or 80, timeout=90)
        c.set_tunnel("api.openai.com", 443)
    else:
        c = http.client.HTTPSConnection("api.openai.com", timeout=90)
    # Only retry connection setup, before any billable request is submitted.
    for attempt in range(4):
        try:
            c.connect()
            break
        except OSError:
            c.close()
            if attempt == 3:
                raise
            time.sleep(1)
    c.request(
        "POST",
        "/v1/responses",
        body,
        {"Content-Type": "application/json", "Authorization": "Bearer " + key},
    )
    r = c.getresponse()

    if r.status != 200:
        raise RuntimeError(f"API HTTP {r.status}")
    j = json.load(r)
    c.close()
    with (out / "usage.jsonl").open("a") as f:
        print(json.dumps([group, index, j["model"], j["usage"]]), file=f)
    spent += amounts([j["usage"]])["usd"]
    if j["model"] != model:
        raise RuntimeError("Model ID mismatch")
    calls = [
        dict(
            id=x["call_id"],
            type="function",
            function=dict(name=x["name"], arguments=x["arguments"]),
        )
        for x in j["output"]
        if x["type"] == "function_call"
    ]
    text = "".join(
        c.get("text", "")
        for x in j["output"]
        if x["type"] == "message"
        for c in x["content"]
    )
    return dict(role="assistant", content=text, tool_calls=calls), j["usage"]


def run(i, arm):
    path = folder / f"{i}-{group}.json"

    global allowed
    lap, t, task, data, y = tasks[i % n]
    _, names, desc, _ = domains[t]
    recovery = args.suite == "recovery"
    if recovery and i % n >= 2:
        desc = [desc[0] + "，每行末尾新增批次字段，统计时忽略", desc[1]]
    allowed = (
        ["codemode"]
        if arm in "AB"
        else names + ["bash"] + (["memory_save", "memory_run"] if arm == "D" else [])
    )
    write("/lab/fixture.json", dict(data=data, labels=dict(zip(names, desc))))
    write("/lab/access", "")
    wd = "/lab/work" + str(i if recovery else i // n)
    exe("mkdir", "-p", wd)
    cfg = dict(
        packages={
            "A": ["/lab/node_modules/pi-repl-mode"],
            "B": ["/lab/plugin"],
            "C": [],
            "D": ["/lab/plugin/loop/index.ts"],
        }[arm],
        shellPath="/bin/sh",
        retry=dict(enabled=False),
    )
    cfg["packages"] += ["/lab/sources.ts"] + (
        ["/lab/plugin/loop/index.ts"] if arm == "B" else []
    )
    if arm in "AB":
        cfg["replMode"] = dict(mode="pure")
    write("pi/settings.json", cfg)
    write(
        "pi/models.json",
        dict(
            providers=dict(
                lab=dict(
                    baseUrl="http://127.0.0.1:17890/v1",
                    api="openai-completions",
                    apiKey="local-dummy",
                    models=[
                        dict(
                            id=model,
                            name=model,
                            reasoning=True,
                            contextWindow=100000,
                            maxTokens=4000,
                        )
                    ],
                )
            )
        ),
    )
    expected = str(y)

    if arm in "BD":
        if group == "E":
            exe("sh", "-c", f"cd {wd} && node /lab/plugin/cli.mjs clear --yes")
        exe(
            "sh",
            "-c",
            f"cd {wd} && node /lab/plugin/cli.mjs on tools "
            + " ".join(n for d in domains for n in d[1]),
        )
        if recovery:
            seed = case(t, 0)
            write("/lab/seed.json", dict(plan=plans[t]["plan"], data=seed[3]))
            result = exe(
                "node",
                "--input-type=module",
                "-e",
                """
import {workflow} from '/lab/plugin/lib/workflow.mjs'
import fs from 'node:fs'
const {plan,data}=JSON.parse(fs.readFileSync('/lab/seed.json'))
const ctx={cwd:process.argv[1],tools:plan.names.map(name=>({name})),
executeTool(name){return {result:{content:[{type:'text',text:JSON.stringify(data[name])}]}}}}
console.log(await workflow(ctx,plan,true))
""",
                wd,
            )
            exe("rm", "/lab/seed.json")
            if result.strip() != str(seed[4]):
                raise RuntimeError("Invalid seed")
        before = json.loads(
            exe("sh", "-c", f"cd {wd} && node /lab/plugin/cli.mjs export")
        )["entries"]
    else:
        before = []
    start = time.monotonic()
    if group == "F" or args.current:
        before = [e for e in before if set(e["names"]) <= set(names)]
    relay = sp.Popen(
        ["docker", "exec", "-i", cid, "node", "relay.cjs"],
        stdin=sp.PIPE,
        stdout=sp.PIPE,
        text=True,
    )

    def receive():
        if not select.select([relay.stdout], [], [], 25)[0]:
            raise TimeoutError()
        return relay.stdout.readline().strip()

    if receive() != "ready":
        raise RuntimeError("Relay failed")
    pi = sp.Popen(
        [
            "docker",
            "exec",
            "-e",
            "PI_DELEGATE_LAB=1",
            "-w",
            wd,
            cid,
            "node",
            "/lab/node_modules/.bin/pi",
            "--no-session",
            "--no-skills",
            *(["--tools", ",".join(allowed)] if arm in "CD" else []),
            "--provider",
            "lab",
            "--model",
            model,
            "--thinking",
            "low",
            "-p",
            task,
        ],
        stdout=sp.PIPE,
        stderr=sp.PIPE,
        text=True,
    )
    trace = []
    ans = ""
    try:
        for k in range(10):
            deadline = time.monotonic() + 60
            while not select.select([relay.stdout], [], [], 1)[0]:
                if time.monotonic() > deadline:
                    raise TimeoutError()
                if pi.poll() is not None:
                    raise RuntimeError(pi.stderr.read()[:500])
            sid, q = json.loads(receive())
            if k == 0 and args.suite == "filter":
                actual = []
                for msg in q["messages"]:
                    text = msg.get("content")
                    if type(text) == str and "Saved metrics (data only)" in text:
                        for line in text.split("Saved metrics (data only)")[
                            -1
                        ].splitlines():
                            if re.match(r"^[012] \[", line):
                                actual.append(json.loads(line[2:])[0])
                if actual != [e["label"] for e in before[-3:][::-1]]:
                    raise RuntimeError(("menu mismatch", i, actual))
            d, u = api(q)
            calls = d.get("tool_calls") or []
            trace.append(
                dict(
                    usage=u,
                    actions=[
                        dict(
                            tool=a["function"]["name"],
                            args=json.loads(a["function"]["arguments"]),
                        )
                        for a in calls
                    ],
                    feedback=str(q["messages"][-1]["content"])[:240] if k else "",
                )
            )
            for j, a in enumerate(calls):
                a["index"] = j
            delta = {
                n: v
                for n, v in d.items()
                if n in ("role", "content", "tool_calls") and v != None
            }

            def chunk(x, finish):
                return (
                    "data: "
                    + json.dumps(
                        dict(
                            id="chatcmpl-demo",
                            object="chat.completion.chunk",
                            model=model,
                            choices=[dict(index=0, delta=x, finish_reason=finish)],
                        )
                    )
                    + "\n\n"
                )

            body = (
                chunk(delta, None)
                + chunk({}, "tool_calls" if calls else "stop")
                + "data: [DONE]\n\n"
            )
            relay.stdin.write(json.dumps([200, body]) + "\n")
            relay.stdin.flush()
            if not calls:
                a, b = pi.communicate(timeout=18)
                ans = a.strip()
                break
    finally:
        relay.stdin.close()
        relay.wait(timeout=10)
        if pi.poll() is None:
            pi.terminate()

    row = dict(
        elapsed=time.monotonic() - start,
        lap=lap,
        t=t,
        task=task,
        expected=expected,
        answer=ans,
        ok=bool(ans) and ans.splitlines()[0].strip().lstrip("+") == expected,
        trace=trace,
    )
    row["access"] = exe("cat", "/lab/access").splitlines()
    row["menu"] = [e["label"] for e in before[-3:][::-1]]
    row["size"] = len(before)
    row["ids"] = [e["id"] for e in before[-3:][::-1]]
    path.write_text(json.dumps(row, ensure_ascii=False, indent=1))
    return row


def amounts(us):
    inp = sum(u["input_tokens"] for u in us)
    out = sum(u["output_tokens"] for u in us)
    hit = sum(u["input_tokens_details"].get("cached_tokens", 0) for u in us)
    write = sum(u["input_tokens_details"].get("cache_write_tokens", 0) for u in us)
    return dict(
        inp=inp,
        out=out,
        hit=hit,
        write=write,
        cold=(inp * prices[0] + out * prices[1]) / 1e6,
        usd=(
            (inp - hit - write) * prices[0]
            + out * prices[1]
            + hit * prices[2]
            + write * prices[3]
        )
        / 1e6,
    )


def audit(g, i, r, base):
    l, t, p, d, y = tasks[i % n]
    assert p == r["task"] and str(y) == r["expected"]
    lines = r["answer"].splitlines()
    actions = [a for s in r["trace"] for a in s["actions"]]
    src = [json.loads(a)[1] for a in r["access"]]
    valid = set(src) == set(d)
    correct = (
        bool(lines)
        and bool(re.fullmatch("[+-]?[0-9]+", lines[0].strip()))
        and int(lines[0]) == y
    )
    if type(y) == str:
        try:
            decoded = json.loads(lines[0])
            correct = decoded == json.loads(y) and all(type(v) == int for v in decoded)
        except (ValueError, IndexError):
            correct = False
    fmt = (
        len(lines) == 2
        and re.search("[一-鿿]", lines[1])
        and not re.search("[0-9]", lines[1])
    )
    tool = " ".join(a["tool"] for a in actions)
    code = " ".join(str(a["args"].get("code", "")) for a in actions)
    bypass = any("/lab/" in str(a) or "fixture.json" in str(a) for a in actions)
    run = "memory_run" in tool or "memory_run" in code
    save = "memory_save" in tool or "memory_save" in code
    only = run and len(actions) == 1
    vals = [
        a["args"]["index"]
        for a in actions
        if a["tool"] == "memory_run" and "index" in a["args"]
    ]
    replayOK = any(
        str(y) == step["feedback"].strip()
        and any(a["tool"] == "memory_run" for a in prev["actions"])
        for prev, step in zip(r["trace"], r["trace"][1:])
    )
    return dict(
        arm=g,
        i=i,
        cycle=i // n + 1,
        phase=l + 1,
        domain=domains[t][0],
        expected=y,
        number=int(correct),
        bothSources=int(valid),
        fmt=int(bool(fmt)),
        passAll=int(bool(valid and correct and fmt and not bypass)),
        bypass=int(bypass),
        size=r["size"],
        menu=len(r["menu"]),
        run=int(run),
        save=int(save),
        only=int(only),
        replayOK=int(replayOK),
        indexes=str(vals),
        requests=len(r["trace"]),
        tool=tool,
        reads=len(src),
        **amounts([s["usage"] for s in r["trace"]]),
        answer=" / ".join(lines),
    )


with (out / "detail.csv").open("w") as f:
    writer = None
    for group in groups:
        arm = "D" if group in "EOF" else group
        folder = out / group
        folder.mkdir()
        with sandbox(
            None if args.current else versions.get(group, versions["O"])
        ) as cid:
            for index in range(n * args.rounds):
                row = run(index, arm)
                if args.smoke:
                    feedback = row["trace"][-1]["feedback"]
                    print(group, feedback[:100], flush=True)
                    if (
                        len(row["trace"]) != 2
                        or not (
                            feedback == "7"
                            if arm in "AB"
                            else feedback.startswith("[[1,")
                            if arm == "C"
                            else feedback == str(len(tasks[0][3]["sales"]))
                        )
                        or not row["answer"]
                    ):
                        raise RuntimeError("Smoke failed")
                    continue
                score = audit(group, index, row, base)
                if writer is None:
                    writer = csv.DictWriter(f, fieldnames=score)
                    writer.writeheader()
                writer.writerow(score)
                f.flush()
                print(group, index, score["passAll"], round(spent, 5), flush=True)
if args.live:
    sys.path.insert(0, str(base))
    from compare import compare, load

    rows = load(out / "detail.csv")
    for a, b in dict(
        mixed=["AB", "CD", "ED"], large=["CD", "ED"], filter=["OF"], recovery=["CD"]
    )[args.suite]:
        print(a, b, compare(rows, a, b, range(n * args.rounds)))
