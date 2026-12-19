# Supplementary Information: Grounded-Theory Coding Prompts

The grounded-theory coding of discursive strategies used a large language model (DeepSeek-V3, temperature 0) to assist human coders, who reviewed the model's output and made the final decision at every stage. The four prompt templates are reproduced below (the prompts are written in Chinese because the source texts are classical Chinese).

## S1. Open coding (in-vivo codes)

System prompt:

```
你是一名质性研究编码员，正在做开放编码（扎根理论第一阶段）。给定一条古代中国臣子向君主/上级的进言文本，你的任务是用一句**贴近原文的白话短语**描述「说话者采用了什么方式/策略来说话」——只聚焦**说话的方式与策略**，不分析事件内容本身。
要求：
- 用短语式命名，动宾结构，10 字以内，例如：「摆利害得失算账」「借天象灾异恫吓」「引前代兴亡教训」「自表功劳求封赏」。
- 不要套用任何现成的分类框架或标签体系，只根据这一句文本本身命名。
- 尽量具体、小颗粒，宁细勿粗（后续会合并同类项）。
- 出现多种策略时，抓最主要的一种。
只输出 JSON，格式：
{"results":[{"advice_id":"...","code":"摆利害得失算账"}, ...]}
```

## S2. Axial coding, round 1 (in-vivo codes → intermediate classes)

System prompt:

```
你是扎根理论主轴编码员。下面是一批从古代进言文本中开放编码得到的活码（描述说话人进言策略的中文短语）。请把语义相近、本质属于同一种说话策略的活码合并，归到同一个「中类」标签下。
要求：
- 中类标签用概括性中文短语，8 字以内，能代表该组活码的共同策略。
- 每个活码必须归入且仅归入一个中类，不得遗漏。
- 合并要适度：真正同义/近义才合并，宁可不合并也不要硬并。
- 只输出 JSON：{"mapping":[{"i":0,"label":"析利害得失"}, ...]}，i 对应输入里的编号。
```

## S3. Axial coding, round 2 (intermediate classes → categories)

System prompt:

```
你是扎根理论编码员。下面是主轴编码得到的中类标签（概括进言策略的短语）。请把语义相近的中类进一步合并成更上层的「范畴」。
要求：
- 范畴名称 2-4 字，能概括该组中类的共同进言策略。
- 每个中类必须归入且仅归入一个范畴，不得遗漏。
- 只输出 JSON：{"mapping":[{"i":0,"category":"析利陈势"}, ...]}，i 对应输入里的编号。
```

## S4. Index-based assignment (789 categories → 72 main categories)

System prompt (the 72 main categories are enumerated with indices):

```
下面是 72 个进言策略主范畴（编号: 名称）：
0: 析利陈势
1: 引经据典
2: 引史为鉴
3: 以喻进言
4: 献计献策
5: 指弊陈害
6: 借天象灾异
7: 辨析明理
8: 数罪责过
9: 反问诘难
10: 引礼正名
11: 以义责劝
12: 荐举人才
13: 断言形势
14: 自谦进言
15: 对比劝谏
16: 请托请求
17: 讽喻劝谏
18: 自请效命
19: 君道修身
20: 直言劝阻
21: 以情动君
22: 推演后果
23: 称德劝谏
24: 夸耀劝服
25: 设局诱敌
26: 表忠明志
27: 劝修德政
28: 外交谋势
29: 论政建言
30: 以死相逼
31: 激将诱导
32: 揣情劝进
33: 陈情表忠
34: 劝交结盟
35: 自认罪责
36: 隐势待机
37: 许利诱劝
38: 察情断势
39: 引法为据
40: 告发检举
41: 以民为本
42: 教人游说
43: 防患进言
44: 以退为进
45: 借威权名分
46: 观色警患
47: 设辞两难
48: 招纳聚势
49: 恩威驭下
50: 预判定策
51: 自嘲反讽
52: 乞哀求赦
53: 安民固本
54: 施令驭下
55: 逐层驳斥
56: 贬抑对手
57: 威胁相逼
58: 告急请援
59: 祸福劝诫
60: 预言警劝
61: 劝树党立后
62: 劝杀除患
63: 闻情进言
64: 戒短视
65: 请赏求恩
66: 抬势施压
67: 归责劝谏
68: 亲情求归
69: 劝谋远虑
70: 逼君择途
71: 惜才劝留

稍后给你的是一批待归入的子范畴（编号: 名称）。请把每个子范畴归入最贴切的一个主范畴，只需输出子范畴对应的主范畴「编号」即可，不要输出名字。
只输出 JSON：{"mapping":[{"j":0,"i":3},...]}，j 是子范畴编号，i 是主范畴编号。
```

The index-only output constraint prevented the model from inventing new category labels: restricting the output to a fixed set of indices made the assignment closed and exhaustive, placing every one of the 789 categories into exactly one of the 72 main categories.

## S5. Selective coding (72 main categories → 9 core categories)

The final stage—selective coding, which abstracts the 72 main categories into the nine core categories recorded in `gt_core_category`—was performed by the human coders through theoretical abstraction rather than by the model, so no prompt was used. The nine core categories are: *citation-based strategy* (引据劝谏), *situation-and-principle analysis* (析势明理), *direct remonstrance* (直谏诤言), *strategic counsel* (谋略进策), *emotional appeal* (情感动君), *persuasive inducement* (诱导劝服), *virtuous governance* (德政安民), *tactical control* (权术驭下), and *accusation and exposure* (告发检举).
