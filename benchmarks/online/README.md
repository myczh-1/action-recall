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

## Recovery pilot / 拒绝后恢复

Use the paid command above with `--suite recovery --current --rounds 1` instead of the historical suite and round count. Run `python3 -B benchmarks/online/recovery.py PATH_TO_RUN` for the paired routes. If the system specifies an HTTPS proxy, use a trusted HTTP CONNECT proxy. Connection setup alone is retried up to three times. No model request is automatically resubmitted.

Eight pairs use isolated directories. C starts without the plugin. D starts with one prevalidated workflow from the first six archived plans, saved on the original small input. Seed preparation is local and excluded from the cost. The model chooses whether to replay. Two controls keep the schema. Six cases append an irrelevant batch column to every row of the first feed and update the tool description. This preserves the numeric answer. Order and ticket controls share their underlying data with two changed cases. Results measure response to benign schema drift, not ambiguous or lost data.

A confirmed refusal requires a standalone memory_run followed by the actual unavailable message. A successful answer without that sequence counts toward task quality only. Inspect the next action and both source accesses. Grading checks the first number, source names, two-line format and obvious fixture bypasses. It does not evaluate the prose explanation or guarantee correct reasoning.

### 实测结果 · GPT-6.3 Astra low / Pi 1.8.0

[逐题结果](recovery.csv) · [恢复时生成的六段程序](recovered.json) · [离线复核](check_recovery.py)

|输入|原生综合通过|插件综合通过|原生费用估算|插件费用估算|
|---|---:|---:|---:|---:|
|结构不变|2/2|2/2|$0.032056|$0.031408|
|新增批次列|6/6|6/6|$0.099528|$0.168464|

两次正常复用均成功。六次新增列均先调用 memory_run，收到拒绝后调用 memory_save，重新取数并写出新计算，随后回答。每题模型请求从两次增至三次，变更组费用增加 69.26%。原程序在这类附加列上可能仍可正确运行，这里测的是保守拒绝的代价。两组均通过数值、取数和格式等自动检查，未人工评定解释质量。

新程序逐一在临时空库保存，再对每类 20 份新种子数据回放，120/120 与独立参考值相符。此项不含模型选择，未验证新旧程序共存时下一轮会选哪一个。运行 `python3 -B benchmarks/online/check_recovery.py` 复核。仅一轮、一个模型、每题一个候选，不推断普遍恢复率。

按历史费率每百万输入/输出 8/40 美元估算。本轮无缓存命中。完整配对合计约 $0.33146。另一次 TLS 中断的未完成运行约 $0.04898，单独记录，不参与比较。费用不含预置工作流。
