# Action Recall

[English](README.md) · [我适合用吗？](SHOULD-I-USE.md) · [实验数据](benchmarks/repeatability/README.md) · [在线复现](benchmarks/online/README.md) · [实验文章](docs/article.zh-CN.md)

**保存算法，下次用新数据重算。** 在 Pi 或 OpenCode 里，助手可以把只读计算保存下来。比如每天核算利润，程序重新查询订单、退款和成本，模型只需接收合计值，无需逐行读表。

[复用审计与失败边界](benchmarks/replay/README.md) · 当前源码使用新存储格式。旧库或 Node 主版本升级后，在原目录执行 `action-recall archive --yes` 保留备份，再启用并重新验证。

## 大表计算中，预估 API 费用降低 47.04%

| Pi Agent Loop | 模型请求 | 数值正确 | 计入缓存后的预估费用 |
|---|---:|---:|---:|
| 原生 | 102 次 | 36/36 | $1.2733 |
| **启用 Action Recall** | **72 次** | **36/36** | **$0.6743** |

> 专项测试使用 GPT-6.3 Astra low 和 RC.3，合成数据量放大至 10 倍，12 道题重复三轮。双方均通过全部检查的 35 对任务中，费用降低了 46.45%。
>
> 主要收益来自在本地合并取数和计算。与每题清空工作流的版本相比，保留历史额外节省 **3.94%**。换成小表混合任务，插件比原生 Agent Loop **贵了 44.51%**。[查看对照组与逐题数据](benchmarks/repeatability/README.md)

以下为真实 Pi 插件运行记录，模型和店铺数据为模拟。

![Pi memory_save → memory_run](docs/demo.gif)

[拒绝后恢复测试](benchmarks/online/README.md#recovery-pilot--拒绝后恢复) · 6 次结构变更均恢复，费用增加 69.26%。

## 选一种用法

|你的工作|建议|
|---|---|
|平时直接调用工具，希望保留当前习惯|选 **Agent Loop**。通过 memory_save 计算并保存，用 memory_run 按编号重算。无需 REPL。|
|已经在用 JavaScript REPL 探索数据|选 **REPL**。文件模式会尝试从连续计算中自动保存可重放的程序。|
|反复使用多个只读业务接口|选下方 **Pi 跨工具工作流**。可以只用 Agent Loop。|
|主要写新功能、修改界面，或工具已经直接返回答案|建议先沿用现有方式。若经常重复依赖审计，可只在相关目录开启。|

## 安装和试用

需要 Node.js 22.19+、npm 和已配置模型的 Pi 或 OpenCode。请在可信的空目录试用。下方命令从 GitHub 下载候选版，也可从源码执行 `npm ci && npm pack` 生成安装包。

```sh
npm init -y
npm install --save-dev https://github.com/myczh-1/action-recall/releases/download/v0.1.0-rc.7/action-recall-0.1.0-rc.7.tgz
echo '{"rows":[3,4]}' > data.json
npx --no-install action-recall on data
```

文件模式下只选一个入口。Pi 从同一目录启动。OpenCode 请把对应插件项合并到 opencode.json 并重启。

### Agent Loop

Pi 1.8.0

```sh
pi -e "$PWD/node_modules/action-recall/loop/index.ts"
```

OpenCode 1.16.2

```json
{"plugin":[["./node_modules/action-recall/opencode.mjs",{"mode":"loop"}]]}
```

第一次请助手用 memory_save 计算 data.json 里 rows 的总和。第二次用 memory_run 重算同一指标。Pi 按整包自动加载时，默认入口为 Agent Loop。

### REPL

先停用其他注册 codemode 的插件。

Pi 1.8.0

```sh
pi -e "$PWD/node_modules/action-recall/pi/src/index.ts"
```

OpenCode 1.16.2

```json
{"plugin":["./node_modules/action-recall/opencode.mjs"]}
```

两次都让助手用 codemode 同步读取 data.json，计算 rows 之和并打印一个整数。观察第二次是否调用 reuse(0)。

### 验证是否复用

首次应得到 7。退出，更新示例文件，再用同一入口开启新会话，结果应为 14。

```sh
echo '{"rows":[10,4]}' > data.json
```

第二次完成后运行 `npx --no-install action-recall list` 检查使用次数。模型也可能重新计算。

## 切换到真实项目

在项目根目录安装相同的包，执行 `npx --no-install action-recall on packages`。这个模式只将 packages 下一级子目录的 package.json 提供给回放程序。可以尝试下面的问题。

> 用 codemode 和 Node fs 同步读取 packages 下每个一级子目录的 package.json。内部包由 name 确定，只计算 dependencies。打印一个整数。内部直接依赖一共有多少条有向边？

## Pi 跨工具工作流

在空目录安装包后试用内置的三个模拟接口。这里使用两个网点的合成金额，不用登录店铺。

```sh
npx --no-install action-recall on tools orders refunds costs
pkg="$PWD/node_modules/action-recall"
SHOP_DAY=1 pi -e "$pkg/examples/shop.ts" -e "$pkg/loop/index.ts" --tools orders,refunds,costs,memory_save,memory_run -p '请用 memory_save 汇总所有网点的订单金额减退款和成本，返回利润。'
SHOP_DAY=2 pi -e "$pkg/examples/shop.ts" -e "$pkg/loop/index.ts" --tools orders,refunds,costs,memory_save,memory_run -p '请用 memory_run 按同一口径计算今天的利润。'
npx --no-install action-recall list
```

两天分别应得到 7 和 14。用 list 检查复用次数。示例明确要求使用工具，基准测试让模型自行选择。要在 Pi REPL 内调用工作流，在 tools 模式同时加载 pi/src/index.ts 和 loop/index.ts 以及业务扩展。

换用自己的工具时，先加载可信的 Pi 扩展，只有明确允许、可用空对象调用、返回单条 JSON 文本的只读工具才能参与。白名单由你维护，插件无法判定工具有没有写入副作用。不要加入支付、发信、删除、通用命令或敏感数据接口。每次最多八个不同来源，合计 2 MiB，逐个通过 Pi 的权限检查。程序在 QuickJS 里用 data.工具名读取解析后的结果。工具失败时由主模型接手，之前的读取可能已发生。切换账号或工具语义时使用不同目录。

[助手实测和逐题数据](benchmarks/workflows/README.md)

[三轮混合工作区复测](benchmarks/repeatability/README.md) 中，小表开启工作流后更贵，大表节省包含合并调用的收益。建议先在自己的任务上比较。

## 管理

以下命令接在 `npx --no-install action-recall` 后面。

| 命令 | 作用 |
|---|---|
| on data / on packages | 在当前目录启用一种输入模式 |
| list | 查看模式、脚本编号、复用次数与描述 |
| off | 关闭记忆，保留已有记录和 REPL |
| remove ID | 删除一个脚本 |
| export | 将含代码、描述的 JSON 输出到终端 |
| clear --yes | 清空当前目录全部模式的记录 |

卸载前如需删除数据，先清空。移除 OpenCode 配置或停止使用 Pi 的 -e，然后执行 `npm uninstall action-recall`。修改模式后请开启新会话。

## 先了解这些限制

- 开关默认关闭。启用后文件模式会尝试把本轮前五段连续成功的同步代码合并，忽略前面打印的预览。需要读取允许的文件，最后一段只打印一个整数，合计不超过 8192 个字符。QuickJS 使用当前输入重跑两遍，结果与工具输出相同即可收录，不等最终回复或人工确认。重复运行只能证明这一次输出一致。错误的计算也可能被保存。
- 模型只看到当前模式最近三条脚本的简短描述。工具模式先排除含非白名单或当前不可调用来源的工作流，再取最近三条。多个工作流共用相同工具时仍可能选错。每个目录最多 48 条，满后停止新增。记录以工作目录真实路径区分，建议同一时间只有一个会话写入。每文件最大 512 KiB，总计 2 MiB，最多 256 份清单。不支持通用代码迁移、任意文件操作或自动部署。
- 保存的源码与截取的提问文字以明文放在用户目录的 .repl-memory 中。描述和工具返回值可能传给主模型。禁止用于含敏感资料或密钥的任务。导出文件请自行保管。
- 回放使用受限的 QuickJS 和虚拟文件接口。普通 REPL 仍有当前用户权限。只在可信环境运行。不要用它替代生产审批、财务校验或安全控制。
- OpenCode 1.x 以附加工具方式运行，老版 Bun 使用 Node 子进程。上游 v2 接口仅通过模拟宿主钩子验证，尚未实测完整 v2 客户端。

## 来源与版本

原项目名为 REPL Memory。沿用原存储目录，历史实验保留当时名称。REPL 入口基于[FibonaAI REPL Mode](https://github.com/FibonaAI/repl-mode) (MIT).
