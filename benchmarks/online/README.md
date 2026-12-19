# Reproduce the main Pi experiments / 在线复现

普通用户只安装插件。实验从同一个仓库根目录运行，不需要生产工作区或店铺账号。默认命令只显示规模。使用完整 Git 克隆，浅克隆和源码 ZIP 缺少历史提交。离线分发时用 `git clone action-recall.bundle action-recall`，然后进入目录。

## 1 · Free checks

From the repository root, use Python 3.10+, Node 24, npm and Git. Historical CSV checks need no API key or Docker.

```sh
python3 -B benchmarks/repeatability/check.py
python3 -B benchmarks/tool-filter/check.py
python3 -B benchmarks/online/run.py --suite large --rounds 3
```

For fresh runs on macOS or Linux, install Docker and prepare dependencies. Downloads require network access. Smoke runs use actual Pi and a scripted model on the first task per arm. They test wiring only.

```sh
npm ci --ignore-scripts
npm ci --prefix benchmarks/online --ignore-scripts
docker pull node:24-alpine
python3 -B benchmarks/online/run.py --suite large --smoke
```

## 2 · Optional paid runs / 自费重跑

Only use a trusted checkout. Set OPENAI_API_KEY through your own secret manager on the host. The host sends Pi prompts, synthetic tool data and model outputs to the OpenAI Responses endpoint. Container networking is disabled, with no host project mount or API credential passed to Pi. The plugin and dependencies are copied in. The model may execute code inside the disposable container. Use a dedicated test machine.

`--live` requires a positive USD budget **per invocation** and four user-supplied USD rates per million tokens in input, output, cached read and cache write order. Verify availability, exact returned model ID, reasoning support and rates first. The historical study used gpt-6.3-astra and 8 40 0.4 10 for normalization. Those are historical assumptions only. Input bytes plus a margin and 1,100 output tokens reserve estimated cost before each call. Billing differences remain possible. Set provider limits separately. No automatic retries or resumption. Errors retain partial files. A fresh command starts a new budget.

以下示例需要自行设置 MODEL、BUDGET、INPUT、OUTPUT、HIT、WRITE 环境变量。每次单独运行，不要把密钥写入脚本。先用每组一题检查接口，不能用这一题推断复用收益。

```sh
python3 -B benchmarks/online/run.py --live --suite large --limit 1 \
  --model "$MODEL" --budget "$BUDGET" --rates "$INPUT" "$OUTPUT" "$HIT" "$WRITE"
```

To run a full suite, set SUITE to one row below. Repeat separately for each desired suite.

```sh
python3 -B benchmarks/online/run.py --live --suite "$SUITE" --rounds 3 \
  --model "$MODEL" --budget "$BUDGET" --rates "$INPUT" "$OUTPUT" "$HIT" "$WRITE"
```

| SUITE | Three rounds | Comparison |
|---|---:|---|
| mixed | 450 | A native REPL, B REPL plus workflows, C Agent Loop, D Loop plus workflows, E same as D with memory cleared each task |
| large | 108 | C, D, E on tenfold inputs, 12 tasks per arm per round |
| filter | 180 | D with RC.3 (O) vs RC.4 (F), checking visible labels before execution |

The first two use RC.3 by commit. Add `--current` to test the working tree instead, including ZIP checkouts. The filter comparison requires Git history. Pi 1.8.0 and pi-repl-mode 0.1.0 are locked separately. Study 52 exploratory variants and earlier pilots remain offline evidence only.

## 3 · Read the output

Each invocation creates a private local folder under benchmarks/online/runs with config, per-task traces, live usage and detail.csv. Smoke rows have no scores. Never publish raw traces without review. Compare with [study 52](../repeatability/README.md) and [study 53](../tool-filter/README.md). Historical CSVs are never overwritten.

The printed tuple gives paired count, cheaper second-arm count at uncached rates, uncached and cache-adjusted percentage savings, count with both numbers correct, and uncached savings on that subset. Positive means cheaper. Inspect passAll separately for both sources, correct number, response format and suspicious access. This does not judge explanation quality. Keep failures in overall cost. Check D against E to isolate retained history.

三轮重复相同题目，每轮重新建库。每题一个 Pi 会话，最多十次模型请求。按组串行，原实验部分并发，缓存、服务端版本和抽样会改变结果。换模型、费率或插件版本均需另列。不能把重复轮次当成独立业务场景，也不能把完整插件收益全部归给记忆。
