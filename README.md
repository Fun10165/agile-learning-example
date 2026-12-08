# Agile Learning Example

[![CI](https://github.com/Fun10165/agile-learning-example/actions/workflows/ci.yml/badge.svg)](https://github.com/Fun10165/agile-learning-example/actions/workflows/ci.yml)

一套面向 AI 的学习方法论 Skills。帮你把难啃的概念一步步推出来，记住，并且随时能回看。

---

## 这套系统的三个核心特点

### 1. 自己推出来，不靠 AI 硬灌

普通 AI 讲课，常常一上来就把教科书的成品规则全倒给你。听完觉得好像懂了，合上窗口还是说不清楚。

这里把过程反过来。先摸清你已经会什么，再给你一个最小、最朴素的起点。

后面的每一版，AI 先抛一个旧模型解释不了的真实反例，让你自己试着修补。你的方案有漏洞时，AI 不敷衍夸奖，也不抢先剧透。它只给一个新反例，逼你把漏洞自己找出来。

### 2. 想清机制和记牢术语分开

搭原型时，你可以随便用大白话，不用顾忌标准名词和公式记号。比如把「游程长度」说成「连续 k 个平」，把「位同步」说成「重置接收时钟」。

AI 不会在中途逐字打断你的思路，只会在后台默默记下这些偏差。

等词不达意开始卡住思考，或者一版收尾时，AI 主动把之前攒下的全部说法一次校清。之后再把这些标准术语和易混点交给 Anki，靠间隔重复记牢。

### 3. 轻重分开，各管各的事

这套方法覆盖深度理解，也留出了轻量通道，不要求每个问题都走重流程。

- **日常随手查**：配一套可选的 macOS 桌面工作台 [learning-workbench](https://github.com/Fun10165/learning-workbench)，快捷键划词或截图，浮窗秒出简短速答。
- **单次讲透与逐步迭代随时切换**：觉得节奏太慢，直接切单次讲解。遇到绕不开的硬核机制，再进逐步迭代。
- **真要记住的才进 Anki**：只把真实卡壳点和关键术语做成卡片，并用校验脚本把住卡片质量。

---

## 怎么开始用

### 路线 A：只要纯 Skills（跨平台，1 分钟）

不想装桌面工具，也不需要 Anki 模板，普通克隆即可：

```bash
git clone https://github.com/Fun10165/agile-learning-example.git
cd agile-learning-example

# 按你用的工具选一行（去掉 --apply 可先预览）：
python3 scripts/link_skills.py --target ~/.claude/skills --apply            # Claude Code
python3 scripts/link_skills.py --target ~/.codex/skills --apply             # Codex
python3 scripts/link_skills.py --target ~/.gemini/config/skills --apply     # Antigravity (agy)
python3 scripts/link_skills.py --target ~/.omp/agent/managed-skills --apply # OMP
```

只想装其中一个 skill，加上 `--skill guided-concept-learning` 即可。

连仓库都不想克隆，直接把仓库地址发给支持导入外部 Skills 的平台（如 Gemini），或复制 [guided-concept-learning/SKILL.md](./guided-concept-learning/SKILL.md) 发给 AI 就能用。

### 路线 B：配 Anki 模板或 macOS 完整工作台

- **要用 Anki 模板**：克隆时加 `--recurse-submodules`，或在已有目录运行 `git submodule update --init`。模板已自带编译好的网页文件，不需要装 Node.js。
- **要用 macOS 全套快捷键工作台**：配合 [Fun10165/learning-workbench](https://github.com/Fun10165/learning-workbench) 使用。

---

## 仓库里有什么

- [guided-concept-learning/](./guided-concept-learning/SKILL.md)：核心概念讲解与敏捷学习工作流。内置 [完整多轮对话范例与反模式对照](./guided-concept-learning/references/dialogue-examples.md) 和 [POSIX 权限演化实例](./guided-concept-learning/examples/posix-perms-notes/README.md)。
- [guided-course-outline/](./guided-course-outline/SKILL.md)：按依赖顺序给一个主题排出章节目录。
- [socratic-tutor/](./socratic-tutor/SKILL.md)：苏格拉底追问与摸底探针（基于 Jane Street 开源版修改，见 [LICENSE.upstream.txt](./socratic-tutor/LICENSE.upstream.txt)）。
- [rigorous-anki-card-authoring/](./rigorous-anki-card-authoring/SKILL.md)：逐张审计、经确认才出包的 Anki 制卡流程，附 [正反例卡片](./rigorous-anki-card-authoring/references/card-examples.md)。
- `scripts/`：卡片格式校验 [lint_cards.py](./scripts/lint_cards.py)、软链脚本 [link_skills.py](./scripts/link_skills.py) 和仓库体检 [check_repo.py](./scripts/check_repo.py)。
- [anki-open-template/](./anki-open-template/README.md)：多题型中文 Anki 卡片模板（可选子模块）。
- [personal/](./personal/README.md)：作者个人的通用 Agent 偏好备份，与上述学习方法无关，外部用户不用加载。

---

> 下面是本仓库用自己的方法写出的第一份起点笔记，原文完整保留：

# 敏捷学习 · v0

这就是本仓库的学习模式。

## 知识范围

按下面的假定来写；哪条与你不符，直接指出，以纠正为准：

- 你学过一些东西，也忘过一些东西；
- 你会用 git 存版本，知道 `git log` 能看到每次提交；
- 你没有读过任何学习方法论，也不需要先读。

## 动机

有人要学一个东西。他读完一遍，过几天只记得名字。笔记写成一整篇，后来想改，不知道从哪里下手；想回看，也看不出当时是怎么想的。

要解决的问题只有一句：**让「理解一个东西」这件事能一步一步推进，每一步都能回看。**

## 模型

- 一份笔记，放进 git 仓库。
- 一次只推进一小步：每一版只回答一个问题。
- 每一版写成完整的一份笔记：读的人只看当前这一份，就能从头理解，不必翻历史。
- 每一版的提交信息写清楚这一版为什么出现：上一版解释不了的什么，把它逼了出来。
- 这一版还解释不了的东西，写在笔记末尾，作为下一版的候选。

例子：学「提交」时，第一版只有「提交是一次快照，记下谁在什么时候改了什么」。读完这一份，读者能说清提交是什么；「快照与把文件复制一份的差别」写进末尾的候选，留给下一版。

## 缺口清单

每个缺口标注类型，类型决定「解决它要做什么」：

- **内在矛盾**：「每一版都完整」与「一次只推进一小步」互相拉扯。完整要求把已有内容都写进来，笔记只会越来越长；模型没有说长到什么程度该停。
- **未 spec 清楚**：「一个问题」有多大，没有定义。「提交是一次快照」算一个，「快照怎么存」算不算另一个？
- **未 spec 清楚**：末尾的候选只写了「解释不了的东西」，没有说先做哪一条。

## 概念覆盖审计

- **笔记**：本版唯一的工作产物，一份 markdown 文件。
- **版本**：一次提交所对应的笔记状态。
- **完整**：读者只读当前版本、不翻历史，就能理解模型里的每个机制。
- **候选**：本版模型解释不了、留给下一版的问题。
- **提交信息**：随提交记录的一句话，写明「这一版为什么出现」。

---

## 深入介绍：什么是「敏捷学习」

### 为什么要换一种学法

学操作系统、网络协议、编译原理、形式化验证这类机制型知识，死背定义没有用。

真正算懂了，得答得出四个问题：它为什么存在？被什么矛盾逼出来？边界在哪里？改动一处会怎样？

直接读教科书，或让 AI 一口气讲完，你拿到的是演化了几十年的成品。规则排成一排，看不出哪条是必然设计，哪条只是工程取舍。

线性写成的长笔记也有同样的问题。后来理解加深了，前面很难改，只能不断往后硬贴。过几个月再翻，早就忘了当初是怎么想通的。

### 用 git 一版一版把理解搭出来

敏捷学习把一份 Markdown 笔记放进独立的 git 仓库，按版本重演这套机制的诞生过程。

**先看位置，再进起点。** 动笔之前，先花几句话看清同类方案各自服务什么场景。比如落盘用 B+ 树，内存读多写少用 AVL，高频改写用红黑树。先知道它为什么站在这个位置，学起来才不别扭。

**从真正的 `v0` 起步。** `v0` 刻意保持粗糙，只用你已知的前提就能自然想到。绝不从教科书成品里扣掉几条规则冒充起点。
- 学 POSIX 权限，`v0` 只有最简单的 `rwx` 九位模型。
- 学计算机网络，`v0` 只有两台机器连一根理想铜线发高低电平。
- 学形式化验证，`v0` 只有无循环的函数和逐路径符号代换。

**每版只解一个真矛盾。** 当前模型跑不通的地方，写进笔记末尾的「缺口清单」，永远先解内在矛盾。下一版只回答其中一条，提交信息固定写成「动机 → 机制」。

**工作区永远只留一份完整笔记。** 升级到新版时，把新机制融进全文重写，不在末尾堆补丁。过去长什么样，全由 git 历史保存。

### 翻开 `git log`，看到的是一整条思考轨迹

仓库自带的 `posix-perms-notes` 是一份真实演进实例，从 `v0` 到 `v7` 的提交记录长这样：

```bash
git log --oneline --reverse -- guided-concept-learning/examples/posix-perms-notes/
```

```text
61f7b9a v0: 多人共享机器的访问控制需求 → owner/group/others 与 rwx 的九位模型
59428c7 v1: 两类现实矛盾（公共目录互删、普通用户改密码） → 三个特殊位融入统一的模式位模型
e9df9fd v2: 一个人同时属于多个组的现实 → 「同组」判定覆盖其全部组身份
84b3295 v3: 文件总以路径形式被访问 → 目录的 x 位按「逐级穿越」判定
1c98fd3 v4: 「身份」一词需要定义 → 判定的一方是进程，携带一组身份字段；补归类顺序（命中即停）
ce6539e v5: 系统需要能跳出用户秩序的角色 → 判定前置「特权」分支（uid 0 / 能力；执行位是唯一保留）
38f43e3 v6: 程序给期望值、用户要收缩 → 创建时刻三条规则（umask 取差集、属主、组）
2d5ee41 v7: 判定发生在哪一刻 → 打开时一次性授权（已打开句柄不再重新判定）
```

想看最初的极简 `v0` 长什么样，直接只读查看第一条提交即可：

```bash
git show 61f7b9a:guided-concept-learning/examples/posix-perms-notes/README.md
```

几个月后重新打开这个仓库，只要扫一眼提交记录和最新版笔记，很快就能接回当初的思路。

### `v1` 之后怎么和 AI 一起推进

交付 `v0` 这一轮，只确认起点清不清楚，不塞考题。

从 `v1` 起，选定一条缺口，AI 先给你一个旧模型翻车的最小场景，让你用大白话试着修。

你的修法有漏洞时，AI 不硬夸，也不直接端出标准答案。它只抛一个具体反例，推动你自己把漏洞补全，最后再对照业界做法写进新版。真实会话里，学习者就是这样亲手推出过 LLVM 的毒值语义、循环停机的无穷递降法，以及物理层的块编码和比特填充。

推导过程中，日常说法可以先放心用。攒到表达卡壳，或者一版结束时，AI 再一次把标准术语全部校清。

中途突然撞上一个局部盲区（比如 C 语言的 `restrict`），可以随时暂停迭代，让 AI 单次讲透，明白后再回到主线。

想看这段节奏在真实对话里长什么样，直接翻 [dialogue-examples.md](./guided-concept-learning/references/dialogue-examples.md)。

### 最后怎么接上 Anki，记牢又不爆卡量

学明白之后，不必把整份笔记硬背下来。当前版笔记是地图，Anki 卡片只是地图上的检查点。

- **深度跟随版本**：每张卡绑定笔记的版本号和提交记录，绝不考这一版还没讲到的内容。不太重要的主题做到 `v0` 就停，只给 `v0` 制卡。
- **只收真正值得记的点**：重点收三类——当时卡壳或猜错的地方、半生不熟的一组关联机制，以及刚校准过的标准术语。
- **笔记升级，旧卡同步复审**：机制没变就保留，改写了就重做，淘汰了就删掉，卡组不会越积越旧。

---

## 开源协议

- 本仓库采用 [AGPL-3.0-or-later](./LICENSE) 开源协议。
- 子模块 `anki-open-template/` 保留其上游 [GPL-3.0-only](./anki-open-template/LICENSE) 协议。
- `socratic-tutor/` 衍生自 [janestreet/agent_skills](https://github.com/janestreet/agent_skills)（MIT License，Copyright (c) 2026 Jane Street Group, LLC），完整上游版权与许可声明保留在 [socratic-tutor/LICENSE.upstream.txt](./socratic-tutor/LICENSE.upstream.txt)；本仓库内的增量修改按 `AGPL-3.0-or-later` 发布。

## 仓库体检

```bash
python3 scripts/check_repo.py
```
