# REPL Memory

[English](README.md) · [实验文章](docs/article.zh-CN.md) · [逐题记录](benchmarks/detail.csv)

让 Pi 和 OpenCode 记住上一次计算用的脚本。再次遇到同类问题时，主模型可以选择脚本，在当前数据上重新运行。没有合适的候选时，模型照常写代码。

这是基于 [FibonaAI REPL Mode](https://github.com/FibonaAI/repl-mode) 的独立实验分支，包含 REPL。请先停用其他注册 codemode 的插件。支持 Node 22.19 及以上，实测 Node 24。需要你已配好主模型。

## 三分钟试用

新建一个可信的空目录，将下载的 tgz 放进去，在该目录执行。也可以从源码目录运行 `npm ci && npm pack` 生成安装包。

```sh
npm init -y
npm install --save-dev ./repl-memory-0.1.0-rc.2.tgz
echo '{"rows":[3,4],"limit":0}' > data.json
npx --no-install repl-memory on data
```

**Pi 1.8.0** 在项目根目录执行以下命令。

```sh
pi -e "$PWD/node_modules/repl-memory/pi/src/index.ts"
```

**OpenCode 1.16.2** 将插件路径添加到项目的 opencode.json，保留原来的其他插件，再启动 opencode。

```json
{"plugin":["./node_modules/repl-memory/opencode.mjs"]}
```

在两次新会话中提出相同请求。

> 请用 codemode，通过 Node fs 同步读取 data.json，用 console.log 打印一个整数。求 rows 里所有数字之和。

第一次应为 7。退出后修改示例数据，再开启同一目录下的新会话。

```sh
echo '{"rows":[10,4],"limit":0}' > data.json
```

第二次应为 14。查看工具调用中是否出现 `reuse(0)`，或用下面的 list 查看次数。模型可能选择重新编写。正确答案本身不代表已复用。

## 切换到真实项目

在项目根目录安装相同的包，执行 `npx --no-install repl-memory on packages`。这个模式只将 packages 下一级子目录的 package.json 提供给回放程序。可以尝试下面的问题。

> 用 codemode 和 Node fs 同步读取 packages 下每个一级子目录的 package.json。内部包由 name 确定，只计算 dependencies。打印一个整数。内部直接依赖一共有多少条有向边？

## 管理

以下命令接在 `npx --no-install repl-memory` 后面。

| 命令 | 作用 |
|---|---|
| on data / on packages | 在当前目录启用一种输入模式 |
| list | 查看模式、脚本编号、复用次数与描述 |
| off | 关闭记忆，保留已有记录和 REPL |
| remove ID | 删除一个脚本 |
| export | 将含代码、描述的 JSON 输出到终端 |
| clear --yes | 清空当前目录全部模式的记录 |

卸载前如需删除数据，先清空。移除 OpenCode 配置或停止使用 Pi 的 -e，然后执行 `npm uninstall repl-memory`。修改模式后请开启新会话。

## 先了解这些限制

- 开关默认关闭。启用后只尝试保存每轮第一次调用、同步读取文件、打印单个整数的独立代码。QuickJS 使用当前输入重跑两遍，结果与工具输出相同即可收录，不等最终回复或人工确认。重复运行只能证明这一次输出一致。错误的计算也可能被保存。
- 模型只看到当前模式最近三条脚本的简短描述。每个目录最多 48 条，满后停止新增。记录以工作目录真实路径区分，建议同一时间只有一个会话写入。每文件最大 512 KiB，总计 2 MiB，最多 256 份清单。不支持通用代码迁移、任意文件操作或自动部署。
- 保存的源码与截取的提问文字以明文放在用户目录的 .repl-memory 中。描述和工具返回值可能传给主模型。禁止用于含敏感资料或密钥的任务。导出文件请自行保管。
- 回放使用受限的 QuickJS 和虚拟文件接口。普通 REPL 仍有当前用户权限。只在可信环境运行。不要用它替代生产审批、财务校验或安全控制。
- OpenCode 1.x 以附加工具方式运行，老版 Bun 使用 Node 子进程。上游 v2 接口仅通过模拟宿主钩子验证，尚未实测完整 v2 客户端。

## Pi 的传统工具模式（可选）

如果想保留原生 read 和 bash，使用下面的入口代替前面的 REPL 入口。请勿在同一会话加载两种入口。先在可信项目根目录安装本包，打开 data 模式。

```sh
npx --no-install repl-memory on data
pi -e "$PWD/node_modules/repl-memory/loop/index.ts" --tools read,bash,memory_save,memory_run
```

- memory_save 让主控提交一段独立的同步 JavaScript。受限执行器运行两次，一致时返回本次整数并保存，标签来自用户请求的最后一句。
- memory_run 按当前候选编号对新输入重算。主控也可以跳过这两个工具。
- 两个入口共用同一工作目录的历史库。比较效果时请使用不同目录。关闭记忆会禁用保存与重算，普通工具仍可工作。要移除额外工具，请停止加载此入口。
- 仅在 Pi 中验证了此模式。OpenCode 入口保持不变。

[四组日常助手对照](benchmarks/assistant/README.md) 单独记录了完成数字计算与交接说明的总成本。依赖审计的节费比例不能外推到助手场景。
