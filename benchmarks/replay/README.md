# Replay audit / 复用审计

Run from a clean checkout with Node 24, Python 3 and npm. No model key or local memory is needed.

```sh
npm ci --ignore-scripts
npm test
python3 -B benchmarks/repeatability/check.py
python3 -B benchmarks/replay/check.py
```

[plans.json](plans.json) contains all 18 saved programs from the three 10× runs, with the original memory_run feedback and zero-based CSV pair keys. These are historical extracts, not signed provider receipts. [check.py](check.py) regenerates the same synthetic snapshots and compares the native C first line, recorded D tool feedback, D first line and Python reference. [run.mjs](run.mjs) saves each original program on the initial snapshot and replays it on new inputs through the current workflow implementation in a temporary home. It verifies both tool reads, including cases with unchanged totals. It does not rerun model selection or judge explanation quality.

## 等价性与失败模式

六项任务为退货后销售额、跨仓缺口、工单最终关闭数、班次并集、传递依赖数和多渠道访客数。每项首次和近期复问各一题，三轮使用相同题目。18 个工作流来自模型在首次任务中写下的代码。没有删掉表现差的程序。逐题结果见 [首轮](../repeatability/large/detail.csv) 和 [复验](../repeatability/repeat/detail.csv)。

| 检查 | 结果 | 解释 |
|---|---:|---|
| 原生重算、历史工具输出、最终数值、新版回放、参考值 | 18/18 一致 | 其中 3 次前后数值相同，另核对取数调用 |
| 新种子 21–40 | 360/360 正确 | 6 类 × 20 份新输入，每份有 3 个程序，未重新调用模型 |
| 全部来源为空表 | 18/18 正确 | 这六项指标的参考值均为零 |
| 首行末列变字符串 | 旧版 18 次返回整数，新版全部拒绝 | 没有定义合法答案 |
| 删除首行末列 | 旧版 14 次返回整数，4 次拒绝，新版全部拒绝 | 同上 |
| 首行末列为 null | 旧版 17 次返回整数，1 次拒绝，新版全部拒绝 | 同上 |

旧版为 41adb11。可用该提交的 lib 目录在独立副本中运行同一套检查，旧版会触发异常样本断言。异常输入有整数输出称为未拦截，不能据此认定业务数值必然错误。独立单测还覆盖一行变五万行、超过总量限制、损坏文件、过期版本和程序内容变动。

## 何时值得尝试

计入缓存，D 相对 C 的配对总费用降幅，正数表示节省。只取相同顺序的首次和近期复问。每轮每类只复问一次。

| 数据规模 | 首次 | 近期复问 | 合计 | 配对数 |
|---|---:|---:|---:|---:|
| 1× | −53.53% | −9.05% | −31.27% | 36 |
| 4× | −15.81% | +7.51% | −4.19% | 12 |
| 10× | +39.20% | +54.51% | +47.04% | 36 |

1× 混合全程包含口径变化等额外题目，90 对合计 −44.51%。4× 仅一轮且复制分块，10× 引入独立分块，数据量和多样性没有完全分离。10× 按计缓存费用 36/36 更省，原报告的 34/36 为无缓存口径。47.04% 属于历史 RC.3 整体插件，不能当作当前版本的实测费用。

对于自己仓库，若首次额外费用为 F，后续每次平均净节省为 S 且 S > 0，粗略回本复问次数为 ceil(max(0,F)/S)。若 S ≤ 0，增加重复次数没有可证明的收益。必须包含失败、重试、候选提示和维护费用。当前样本无法确定普遍适用的行数或复问频率门槛。

## 存储与执行边界

- Pi tools 检查顶层结构、同质数组、元组列类型或扁平对象字段。允许空数组，首次为空时无法推断以后非空行的类型。异质表可能被保守拒绝。错误时退回普通工具，失败不计复用。data.json 与 package.json 文件模式没有表结构契约。
- 同类型换列、单位或口径变更、错误公式、上游过期结果、嵌套内容变化仍可能无提示地算错。两次一致也无法证明任意 JavaScript 都确定。不能把插件当审计系统。
- 新格式记录 Node 主版本和回放格式版本。宿主语义不兼容时维护者须主动提升格式版本，未自动检测 Pi 或 OpenCode 版本。内容 ID 检查意外改动，不防恶意重写。
- 旧格式、截断、条目损坏或版本不一致会停用该目录记忆。不会自动修复、覆盖或迁移。关闭该目录其他写入进程后，在原目录运行 `action-recall archive --yes` 保留 .bak 并移出当前库，再重新启用、重新验证。备份包含明文程序和标签。单写者使用，写入通过临时文件改名完成。
