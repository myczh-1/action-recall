from analyze import *
rs=collect()
check(rs)
def tab(head,body):
 return '|'+'|'.join(head.split())+'|\n|'+'|'.join(['---']*len(head.split()))+'|\n'+''.join('|'+'|'.join(map(str,row))+'|\n' for row in body)
def group(g,subset=rs):
 return [r for r in subset if r['arm']==g]
def base(subset=rs):
 return [sums(group(g,subset)) for g in arms]
def cost(name,subset):
 s=base(subset)
 a,b,c,d=[x['cold'] for x in s]
 return [name,len(subset)//4,*[f'{x:.4f}' for x in (a,b,c,d)],f'{pct(a,b):+.2f}%',f'{pct(c,d):+.2f}%']
def scope(subset):
 ids=set.intersection(*[{r['i'] for r in group(g,subset)} for g in arms])
 return [x for x in rs if x['i'] in ids]
def stage(*laps):return [r for r in rs if r['lap'] in laps]
def stats(g):
 r=group(g);s=sums(r)
 return [g,s['ok'],s['formatOK'],s['requests'],s['tools'],s['inp'],s['out'],round(s['cold'],5),round(s['usd'],5),round(statistics.median(x['elapsed'] for x in r),1)]
def action(g):
 z=group(g)
 calls=Counter(c for r in z for c in r['calls'].split())
 bank=read(g+'-banks.json')
 n=sum(map(len,bank))
 hits=sum(e['uses'] for entries in bank for e in entries)
 assert hits<=sum(r['repeat'] for r in z)
 return [g,sum(r['menu'] for r in z),n,hits,sum(r['good'] for r in z),sum(r['repeat']>0 and r['tools']==1 and r['good']==1 for r in z),sum(r['repeat']>0 and r['tools']>1 for r in z)]
def detail(g):
 z=group(g)
 return ', '.join(f'{k} × {v}' for k,v in sorted(Counter(c for r in z for c in r['calls'].split()).items()))
s=base()
head='切片 题数 A美元 B美元 C美元 D美元 B相对A节费 D相对C节费'
report=f"""# 50　AI 日常助手的四组对照

2026-12-19 · 独立 Pi 1.8.0 · GPT-6.3 Astra low · 36 个配对点，144 个新会话

A 原生 pi-repl-mode 0.1.0；B REPL Memory 被动捕获；C 传统 Pi Agent Loop，开放 read 与 bash；D 在 C 的基础上增加 memory_save 与 memory_run，保存工具在同一调用中运行并返回结果。B 与 D 的存储互相隔离。C 可以在 shell 中执行 Node 程序，不等于纯自然语言推理。

## 全量结果

{tab('组 数字正确 数字及格式合格 请求 工具调用 输入 输出 无缓存美元 计缓存美元 中位秒',[stats(g) for g in arms])}

首行须为可解析整数，按独立 Python 参考逐题判分。格式合格还要求实际调用工具、恰好两行、第二行包含中文且不含阿拉伯数字。文字语义另看 review.md。这些检查不能证明建议的业务质量。每个配对点各跑一次，按会话实际工具交互计量，未按重试次数删题。

{tab(head,[cost('全程',rs),cost('四方数值都对',scope([r for r in rs if r['ok']])),cost('首期',stage(1)),cost('同一口径再问',stage(2,3,6)),cost('临时改口径',stage(4)),cost('恢复旧口径',stage(5))]+[cost(n,[r for r in rs if r['t']==t]) for t,n in enumerate(names)])}

正值代表节省，负值代表增加。每百万普通输入 8、输出 40、缓存读 0.4、缓存写 10 美元，仅为跨实验统一估算。合计无缓存约 ${sum(x['cold'] for x in s):.3f}，含缓存约 ${sum(x['usd'] for x in s):.3f}。未计本地设备、工具维护、模型供应商账单调整。分组并行，耗时含网络，不作为速度结论。

## 评分勘误

原始轨迹保留采集时的 expected 与 ok。第 4 期客服题（i=21）要求同一工单、同一事件序号只取最后一行，再看是否曾经关闭。原参考答案 15 误计了两张已被后续同序号记录覆盖的工单。按题面复算为 13，统一用于四组。两套初始参考都遗漏了同一条规则。修正只影响离线判分，主模型从未见过参考答案，未重跑或剔除该题。最终以 detail.csv 的 expected、ok 为准。

## 复用经过

{tab('组 有候选会话 库存条目 成功回放次数 回放数值符合本题 直接单次命中会话 回放且另用工具会话',[action(g) for g in 'BD'])}

有候选表示请求中出现了菜单提示。库存含重复实现，成功回放表示引擎返回了整数，是否满足本题另核对。调用记录按工具后紧接的反馈判读。回放后查看原始数据可能出于核验需求，不能一律算作重写。

"""+'\n'.join(f'- {g}　{detail(g)}' for g in arms)+f"""

## 六期走势

{tab(head,[cost(str(i),stage(i)) for i in range(1,7)])}

## 方法与边界

六类工作区每期各有一份新合成 JSON。相同轮次的四组使用逐字相同的提问和同一份输入。会话之间不携带对话，只延续各自的本地目录。提示要求使用工具核算、首行报一个数、第二行写交接说明与核查建议。第 4 期切换指标，第 5 期恢复原定义。这两期所有题的新旧口径答案都不同。三种说法模拟交接，没有真实团队参与。

实验覆盖个人日程、电商、客服、项目、报销和内容运营。没有真实账户、联网操作、邮件、日历服务、审批或生产写入。每类只有一条时间序列，不能推断一般助手工作或整体模型排名。原生组也能写 JS，REPL 和 Agent Loop 同时改变运行环境与工具协议。两种 Memory 的收录机制也不同，差额不能只归因于推理能力。各组工具schema、提示开销、历史返回、复查和最终回复均计费。

## 复核

在本目录用 Python 3.11+ 运行 `python3 validate.py`、`python3 analyze.py --final` 和 `python3 report.py`。均离线，不执行模型生成的代码。tasks.py 固定输入生成，validate.py 用另一种实现复算。各组目录含题目、答案、工具参数、截断反馈与完整 usage。库文件含脚本，请仅作为文本查阅。detail.csv 的 i 从 0 开始。工具反馈只保留前 240 字符用于审计，计费用原始响应记录。
"""
Path('README.md').write_text(report.replace('；','。'))
def diagnosis():
 b=group('B');d=group('D')
 first=Counter()
 for r in b:
  j=read(f"B/{r['i']}-B.json")
  steps=j['trace']
  code=steps[0]['actions'][0]['args'].get('code','') if steps[0]['actions'] else ''
  fb=steps[1]['feedback'].strip() if len(steps)>1 else ''
  first['缺少同步文件读取' if 'readFileSync' not in code else '首段有读取但非单整数' if not re.fullmatch(r'-?\d{1,32}',fb) else '首段形式合格']+=1
 def pair(x):
  hits={r['i'] for r in x}
  return [r for r in rs if r['i'] in hits]
 cuts=[('仅调用一次回放',[r for r in d if r['repeat'] and r['tools']==1]),('回放且另用工具',[r for r in d if r['repeat'] and r['tools']>1]),('未回放',[r for r in d if not r['repeat']])]
 print('B',first,'D',[(r['i'],r['calls']) for r in d if r['repeat']])
 text='\n## 为什么不一定省\n\nB 首段反馈的形式检查。'+'，'.join(f'{k} {v} 次' for k,v in first.items())+'。第二段即使得到单个整数，也可能依赖第一段创建的变量，当前收录条件会跳过。\n\n'
 text+=tab(head,[cost(tag,pair(x)) for tag,x in cuts if x])
 text+='\n依据 D 实际行为事后分组，四列均取同一批题。回放后有其他工具不一定是冗余，可能是为交接说明核实口径。该分组只解释费用，不能据此推断强制直接回放的收益。\n'
 return text
with Path('README.md').open('a') as f:f.write(diagnosis())
