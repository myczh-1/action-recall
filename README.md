# Action Recall

[中文说明](README.zh-CN.md) · [Should I use it?](SHOULD-I-USE.en.md) · [Benchmark results](benchmarks/repeatability/README.md) · [Reproduce](benchmarks/online/README.md)

**Save the calculation. Run it on fresh data.** Give Pi or OpenCode a reusable, read-only workflow. When you ask for today's profit, the workflow fetches orders, refunds and costs again. The model gets the total without reading every row.

[Replay audit and failure cases](benchmarks/replay/README.md) · This checkout requires a new memory store. Archive older stores with `action-recall archive --yes` before re-enabling. Node major changes also invalidate stored programs.

## 47.04% lower estimated API cost on large tables

| Pi Agent Loop | Model requests | Correct totals | Estimated cost with caching |
|---|---:|---:|---:|
| Native | 102 | 36/36 | $1.2733 |
| **With Action Recall** | **72** | **36/36** | **$0.6743** |

> Targeted benchmark · GPT-6.3 Astra low · RC.3 · 12 synthetic tasks at 10× data volume, repeated three times. Both sides passed all checks on 35 pairs. Savings on those pairs were 46.45%.
>
> Most savings came from combining retrieval and calculation locally. Keeping saved workflows between tasks cut costs by an additional **3.94%** compared with starting empty each time. On small tables with mixed tasks, the plugin **cost 44.51% more** than native Agent Loop. [Results and controls](benchmarks/repeatability/README.md) · [Research notes in Chinese](docs/article.zh-CN.md)

Recorded Pi plugin output with a scripted model and synthetic shop data.

![Pi memory_save → memory_run](docs/demo.gif)

[Recovery pilot](benchmarks/online/README.md#recovery-pilot--拒绝后恢复) · All six schema changes recovered at 69.26% higher estimated cost.

## Pick an entry point

| Your work | Suggested setup |
|---|---|
| Ordinary tool calls | **Agent Loop** adds memory_save and memory_run. No REPL required. |
| Interactive JavaScript exploration | **REPL** can capture repeatable file calculations across cells. |
| Repeated queries across read-only services | **Pi workflows** work with ordinary tools. See the example below. |
| One-off coding or an API already returning the answer | Keep your current setup. Consider enabling only for repeated checks such as dependency audits. |

## Install and try

Use Node.js 22.19+, npm and a configured Pi or OpenCode model. Try the release in a trusted empty directory. To build it from source, run `npm ci && npm pack` in the checkout first.

```sh
npm init -y
npm install --save-dev https://github.com/myczh-1/action-recall/releases/download/v0.1.0-rc.7/action-recall-0.1.0-rc.7.tgz
echo '{"rows":[3,4]}' > data.json
npx --no-install action-recall on data
```

Choose one file-mode entry. Launch Pi from the same directory or merge the matching plugin entry into opencode.json and restart OpenCode.

### Agent Loop

Pi 1.8.0

```sh
pi -e "$PWD/node_modules/action-recall/loop/index.ts"
```

OpenCode 1.16.2

```json
{"plugin":[["./node_modules/action-recall/opencode.mjs",{"mode":"loop"}]]}
```

Ask the assistant to sum rows in data.json with memory_save, then use memory_run in the next session. The Pi package manifest selects Agent Loop by default.

### REPL

Disable other plugins registering codemode first.

Pi 1.8.0

```sh
pi -e "$PWD/node_modules/action-recall/pi/src/index.ts"
```

OpenCode 1.16.2

```json
{"plugin":["./node_modules/action-recall/opencode.mjs"]}
```

Ask codemode to read data.json synchronously and print the sum of rows as an integer. Look for reuse(0) on the next run.

### Check for reuse

Expect 7 on the first run. Exit, change the sample file, then start a new session with the same entry. Expect 14.

```sh
echo '{"rows":[10,4]}' > data.json
```

Run `npx --no-install action-recall list` after the second answer to check use counts. The model may decide to calculate again. OpenCode Agent Loop covers file calculations in 1.x. Only the REPL setup hook was tested in the v2 harness.

## Pi workflows

In an empty directory with the package installed, try the [two-day shop example](README.zh-CN.md#pi-跨工具工作流). Run `npx --no-install action-recall on tools orders refunds costs` and load both the shop extension and the loop entry. Only in tools mode you may also load the Pi REPL entry. Expect 7 and 14 on the two days. Check the use count with `list`.

Allow only trusted read-only Pi tools that take an empty object and return one JSON text block. Names do not enforce read-only behavior. Never allow general commands, writes, or sensitive feeds. Use separate directories for separate accounts. Up to eight distinct calls run sequentially through Pi checks, with a combined 2 MiB input limit. QuickJS sees parsed values under data.NAME. Earlier reads can occur before a failure. The two-run validation repeats only the computation. [Assistant results](benchmarks/workflows/README.md)

[Repeated trials](benchmarks/repeatability/README.md) found higher costs on small inputs. Large-input savings included batching. Check your own workload before enabling memory.

## Scope and trust

* `on packages` exposes immediate `packages/*/package.json` files to replay. `on data` exposes only `data.json`. Run commands in the same project root. `off` disables memory while retaining entries and the REPL.
* `remove ID`, `clear --yes` and `export` manage the local store. Export includes source and labels. Keep exports private. One writer per project is recommended.
* File mode can combine up to five consecutive synchronous cells starting at the first one (8192 characters combined). The last must print one integer. Earlier previews are muted. The plugin checks it twice in a time-limited QuickJS guest with a small virtual filesystem. A matching cell can be saved before the final assistant reply. Results can be wrong even when repeatable. Unsupported scripts stay on the ordinary REPL path. A failed replay asks the model to write code.
* The last three saved entries for the selected mode appear as candidates. In tools mode, candidates must also have all sources currently callable and allowlisted before taking the latest three. Capacity is 48 per project. Inputs are limited to 512 KiB per file, 2 MiB total, and 256 manifests. No network or host module bridge is provided to replay. Ordinary REPL calls still run with user permissions. Use only in trusted directories, without secrets. Do not rely on this for approvals or production changes.
* Opt-in stores code and a short excerpt of the request in plaintext under `~/.repl-memory`, keyed by real working directory. Labels and tool results may reach your configured provider. There is no separate model account, telemetry or team sync. Removing the npm package does not erase history. Clear it first if desired.
* To uninstall, remove the host configuration or stop using `-e`, then run `npm uninstall action-recall`.

## Evidence

On 21 paired Pi dependency audits, 17 pairs were correct on both sides. Those pairs used 11.17% less estimated API spend at uniform uncached rates. The six initial tasks cost 2.00% more. This was a small, deliberately repetitive test using real manifest snapshots, not a general coding benchmark. See the [limits and accounting](benchmarks/README.md).

Run `npm test` with Node, `bun test/v2-smoke.mjs` for the optional Bun harness and `python3 benchmarks/check.py` for the recorded scores. License and changes are listed in LICENSE and NOTICE.

## Origin and versions

Formerly REPL Memory. The existing storage directory and historical benchmark names are preserved. The REPL entry is based on [FibonaAI REPL Mode](https://github.com/FibonaAI/repl-mode) (MIT).
