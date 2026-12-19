# REPL Memory

[Should I use this?](SHOULD-I-USE.md) Give this standalone Chinese assessment guide to your AI assistant before installing.

[中文说明](README.zh-CN.md) · [Research notes in Chinese](docs/article.zh-CN.md) · [Benchmark data](benchmarks/README.md)

A local, opt-in memory for small, repeatable JavaScript calculations in Pi and OpenCode. A saved program reads **today's input** when called again. For example, count internal dependency edges after upgrading a workspace. The agent can also ignore the suggestions and write fresh code.

Release candidate. Based on [FibonaAI REPL Mode](https://github.com/FibonaAI/repl-mode) under MIT. This distribution includes REPL code. Disable other extensions registering `codemode` first.

## Try it locally

Use Node 22.19+ (tested with Node 24), npm and a configured host. From a trusted project, install the downloaded archive. No registry release is required.

```sh
npm install --save-dev ./repl-memory-0.1.0-rc.4.tgz
npx --no-install repl-memory on packages
```

With a source checkout, run `npm ci && npm pack` there and install the generated archive in your project.

**Pi 1.8.0** — launch from the same directory.

```sh
pi -e "$PWD/node_modules/repl-memory/pi/src/index.ts"
```

**OpenCode 1.16.2** — merge this entry into your project's `opencode.json`, keeping existing entries. Restart OpenCode.

```json
{"plugin":["./node_modules/repl-memory/opencode.mjs"]}
```

On 1.x this adds a session-scoped JavaScript tool. A separate v2 setup hook follows the upstream 2.4+ interface and has been tested with a hook harness only. Older Bun hosts use a Node child, so keep Node on PATH. The two hosts do not offer identical tool bridges.

Ask in a fresh session, then ask again after changing a manifest.

> Use codemode and synchronous Node fs. Read packages/*/package.json, group by name, count only dependencies. Print one integer. How many directed internal dependency edges are there?

Run `npx --no-install repl-memory list` to see captured labels, IDs and replay counts. Selection is optional. A matching answer alone does not demonstrate reuse. Look for `reuse(0)` or another index in the tool call.

## Scope and trust

* `on packages` exposes immediate `packages/*/package.json` files to replay. `on data` exposes only `data.json`. Run commands in the same project root. `off` disables memory while retaining entries and the REPL.
* `remove ID`, `clear --yes` and `export` manage the local store. Export includes source and labels. Keep exports private. One writer per project is recommended.
* File mode can combine up to five consecutive synchronous cells starting at the first one (8192 characters combined). The last must print one integer. Earlier previews are muted. The plugin checks it twice in a time-limited QuickJS guest with a small virtual filesystem. A matching cell can be saved before the final assistant reply. Results can be wrong even when repeatable. Unsupported scripts stay on the ordinary REPL path. A failed replay asks the model to write code.
* The last three saved entries for the selected mode appear as candidates. In tools mode, candidates must also have all sources currently callable and allowlisted before taking the latest three. Capacity is 48 per project. Inputs are limited to 512 KiB per file, 2 MiB total, and 256 manifests. No network or host module bridge is provided to replay. Ordinary REPL calls still run with user permissions. Use only in trusted directories, without secrets. Do not rely on this for approvals or production changes.
* Opt-in stores code and a short excerpt of the request in plaintext under `~/.repl-memory`, keyed by real working directory. Labels and tool results may reach your configured provider. There is no separate model account, telemetry or team sync. Removing the npm package does not erase history. Clear it first if desired.
* To uninstall, remove the host configuration or stop using `-e`, then run `npm uninstall repl-memory`.

## Evidence

On 21 paired Pi dependency audits, 17 pairs were correct on both sides. Those pairs used 11.17% less estimated API spend at uniform uncached rates. The six initial tasks cost 2.00% more. This was a small, deliberately repetitive test using real manifest snapshots, not a general coding benchmark. See the [limits and accounting](benchmarks/README.md).

Run `npm test` with Node, `bun test/v2-smoke.mjs` for the optional Bun harness and `python3 benchmarks/check.py` for the recorded scores. License and changes are listed in LICENSE and NOTICE.

## Pi with ordinary tool calls

As an alternative to the REPL entry, opt in with `npx --no-install repl-memory on data` and launch:

```sh
pi -e "$PWD/node_modules/repl-memory/loop/index.ts" --tools read,bash,memory_save,memory_run
```

This optional Pi extension exposes two tools. The agent can calculate and save standalone synchronous JavaScript in the restricted replay environment with `memory_save`, or recalculate a listed metric with `memory_run`. The two entries share a store within a directory. In file mode, load only one entry. Use separate directories for benchmarks. Disable memory with `off` and drop this entry to remove the tools. Ordinary shell commands retain user permissions.

## Pi workflows

In an empty directory with the package installed, try the [two-day shop example](README.zh-CN.md#pi-跨工具工作流). Run `npx --no-install repl-memory on tools orders refunds costs` and load both the shop extension and the loop entry. Only in tools mode you may also load the Pi REPL entry. Expect 7 and 14 on the two days. Check the use count with `list`.

Allow only trusted read-only Pi tools that take an empty object and return one JSON text block. Names do not enforce read-only behavior. Never allow general commands, writes, or sensitive feeds. Use separate directories for separate accounts. Up to eight distinct calls run sequentially through Pi checks, with a combined 2 MiB input limit. QuickJS sees parsed values under data.NAME. Earlier reads can occur before a failure. The two-run validation repeats only the computation. [Assistant results](benchmarks/workflows/README.md)

[Repeated trials](benchmarks/repeatability/README.md) found higher costs on small inputs. Large-input savings included batching. Check your own workload before enabling memory.
