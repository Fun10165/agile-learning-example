# Agile Learning Example

[![CI](https://github.com/Fun10165/agile-learning-example/actions/workflows/ci.yml/badge.svg)](https://github.com/Fun10165/agile-learning-example/actions/workflows/ci.yml)

一套经过大量真实硬核学习场景（形式化验证、操作系统权限、数据结构、计算机网络、微分几何等）反复打磨的 **AI 学习方法论 Skills、完整多轮对话范例与确定性 Anki 制卡门禁**。可零依赖直接导入任意支持 Skills 的 AI 工具使用，也可配合 macOS 轻重双线自动化工作台 [Fun10165/learning-workbench](https://github.com/Fun10165/learning-workbench) 组成完整学习系统。

---

## 核心亮点导览（这套系统到底解决了哪些学习痛点）

普通 AI 讲课最容易让认真思考的学习者难受的毛病非常集中：上来不问基础就猛灌 2,500 字、直接甩出教科书成品公理却不讲动机、跳过专用记号定义、学习者猜出有漏洞的想法时盲目夸赞，或者刚想明白机制却卡在标准术语和复习记忆上。本仓库围绕「真理解 + 低摩擦 + 抗遗忘」建立了六条互相扣合的设计：

1. **把被动听讲翻转为「反例驱动的自主再发明」+ 严禁谄媚的苏格拉底逼问**
   - 推进迭代版本（`v1+`）时，Agent 先只抛旧模型的最小破裂场景，鼓励学习者用大白话或伪代码亲手修补模型。
   - 学习者自己构造的理论有漏洞，或与业界通行方法存在本质差异时，**严禁谄媚硬夸，也严禁抢先剧透标准答案**——每次只抛 1 个具体反例追问，逼出漏洞并推动学习者自己修补，再对照主流路线落盘（真实会话中，学习者借此亲手推出了 LLVM `poison` 语义、自然数无穷递降法、曼彻斯特/块编码与按需比特填充）。
2. **「理解机制」与「记忆符号/标准术语」彻底解耦（原型期延迟式术语校准 + 术语制卡）**
   - 原型推导阶段剥离 LaTeX 和标准术语门槛，允许用「连续 `k` 个平」「一个翻转」「重置接收时钟」这类日常语言顺畅推导机制，绝不中途逐字打断思考流。
   - Agent 后台静默记录全部不规范表述；一旦词汇缺失或歧义成为主要瓶颈（或里程碑版本收尾），**主动一次性集中清账**，列出「你的说法 | 标准术语 | 精确含义与注意点」对照表，后续改用标准术语，并把易混术语与新术语集群纳入 Anki 卡片（理解期零打断，记忆期靠间隔重复高效固化）。
3. **设计空间坐标先于内部机制 + 禁止「教科书公理切片」假 `v0`**
   - 进入具体机制前，先用 3–5 行交待同类方案各自受什么现实约束逼出、当前主题落在哪一格（例如外存页 I/O 用 B+ 树、内存读多写少用 AVL、内存高频改写用红黑树），消除「不知道为什么学它」的抽离感。
   - 起点 `v0` 必须从最原始的动机原型出发（例如学红黑树时若还不了解 2-3 树，就从 2-3 树思想起 `v0`），严禁把成品规范扣掉一两条冒充起点，且交出 `v0` 当轮不塞考题。
4. **前置多次摸底 + 严禁先用后定义 + 信息密度硬护栏**
   - 开讲前先列出 3–5 个直接前置概念速标「熟 / 模糊 / 不了解」（熟的不重复、模糊的 2–3 句精准唤醒、不了解的按依赖讲透），后续进入新分支可随时再摸底，或调用 `socratic-tutor` 轻探针（附抽象层锁定与答错 1–2 题遇阻熔断，杜绝无休止压力测试）。
   - 严禁因为学习者数学/逻辑基础好就跳过领域专用记号、常数或缩写的首次显式定义；单次回复只推进 1–2 条主线，引入陌生概念 ≤ 10 个（全新 ≤ 3 个）。
5. **轻重分层互补：日常速查绝不偏重，深度建模型绝不敷衍**
   - **日常 30 秒查漏补缺 / 划词截图速答**：交由配套 macOS 工作台 [learning-workbench](https://github.com/Fun10165/learning-workbench) 的轻线浮窗（`右⌘+L/K/J`，200 字「本质 / 动机 / 坐标」+ 后台并行搜一手资料），零流程摩擦。
   - **单次讲透 ↔ 敏捷学习随时互切**：本仓库内「单次讲解」和「敏捷学习 `v0 → vN`」在同一主题里共存，觉得节奏偏慢随时切单次讲解，遇到难啃机制随时切敏捷迭代。
   - **分级抗遗忘与确定性工程门禁**：既支持 `rigorous-anki-card-authoring` 的版本绑定七原则严格审计制卡，也配套工作台的 P0 硬卡点原子卡 + P1 半生不熟/术语集群 `mindmap` 树内挖空串联卡；全部机械规则（9 字段完整性、最小信息字数上限、选择题表层长度线索、Cloze 转义、导图挖空）由零依赖脚本 [lint_cards.py](./scripts/lint_cards.py) 强制把关。
6. **完整可照抄的多轮对话范例与反模式对照**
   - 内置 [dialogue-examples.md](./guided-concept-learning/references/dialogue-examples.md)（C 语言形式化验证 `v0 → v5` 完整多轮示范 + 6 组真实翻车反模式对照）和 [card-examples.md](./rigorous-anki-card-authoring/references/card-examples.md)，帮助不同能力的模型快速照抄节奏与避坑。

---

## 怎么选用（按轻重分两条路线）

### 路线 A：只要纯 Skills（轻量、跨平台、1 分钟上手）

适合只想在 Claude Code / Codex / Antigravity / OMP / Cursor / Gemini 网页版里直接用这 4 套学习提示词、**不想装任何桌面工具或拉子模块**的同学：

```bash
# 1. 普通克隆（无需拉 anki-open-template 子模块）
git clone https://github.com/Fun10165/agile-learning-example.git
cd agile-learning-example

# 2. 软链全部 4 个 skill 到你使用的 Agent 目录（预览满意后加 --apply）：
python3 scripts/link_skills.py --target ~/.claude/skills --apply           # Claude Code
python3 scripts/link_skills.py --target ~/.codex/skills --apply            # Codex
python3 scripts/link_skills.py --target ~/.gemini/config/skills --apply    # Antigravity (agy)
python3 scripts/link_skills.py --target ~/.omp/agent/managed-skills --apply # OMP

# 如果只想装其中 1 个 skill（例如只要概念讲解）：
python3 scripts/link_skills.py --skill guided-concept-learning --target ~/.claude/skills --apply
```

> 连仓库都不想 clone 时，直接把本仓库地址发给支持导入外部 Skills 的平台（如 Gemini），或复制 [guided-concept-learning/SKILL.md](./guided-concept-learning/SKILL.md)（顺手附 [dialogue-examples.md](./guided-concept-learning/references/dialogue-examples.md)）发给你的 AI 就能立刻体验。

### 路线 B：需要 Anki 制卡模板，或想要完整 macOS 自动化工作台

- **仅额外需要 Anki 多题型模板**：克隆时加 `--recurse-submodules`（或在已克隆目录执行 `git submodule update --init`），模板已自带构建好的 `front.html` / `back.html` / `styles.css`（无需 Node.js），出卡前跑 `python3 scripts/lint_cards.py cards.json`。
- **想要 macOS 同款全自动工作台**（`右⌘+L/K/J` 全局划词与框选截图秒出轻线、后台并行搜一手资料、搁置仓 `resume` 热启动、P0/P1 双牌组自动导 Anki、MarginNote 5 只读桥接）：配套使用 [Fun10165/learning-workbench](https://github.com/Fun10165/learning-workbench)。

---

## 仓库目录

- [guided-concept-learning/](./guided-concept-learning/SKILL.md)：概念讲解与敏捷学习核心工作流，包含：
  - [examples/posix-perms-notes/](./guided-concept-learning/examples/posix-perms-notes/README.md)：POSIX 权限系统从 `v0` 到 `v7` 的完整 git 演化实例；
  - [references/quality-examples.md](./guided-concept-learning/references/quality-examples.md)：严格定义 vs 表面定义、旅程 vs 词条的基础对照样例；
  - [references/dialogue-examples.md](./guided-concept-learning/references/dialogue-examples.md)：C 语言形式化验证 `v0 → v5` 完整多轮对话范例 + 6 组真实翻车反模式对照。
- [guided-course-outline/](./guided-course-outline/SKILL.md)：按依赖顺序生成面向专家能力的课程目录（只输出章名与节名），再交给前一个 skill 逐节展开。
- [socratic-tutor/](./socratic-tutor/SKILL.md)：带抽象层锁定、目标天花板与遇阻熔断规则的苏格拉底探针与追问教学（衍生自 Jane Street 开源版，上游 MIT 许可见 [LICENSE.upstream.txt](./socratic-tutor/LICENSE.upstream.txt)）。
- [rigorous-anki-card-authoring/](./rigorous-anki-card-authoring/SKILL.md)：版本绑定、逐张七原则审计 + 敌意审计、批准后才出包的 Anki 制卡工作流（含 [card-examples.md](./rigorous-anki-card-authoring/references/card-examples.md) 正反例）。
- `scripts/`：确定性门禁与工具——[lint_cards.py](./scripts/lint_cards.py)（Anki 卡片格式、最小信息与导图挖空检查）、[link_skills.py](./scripts/link_skills.py)（软链到本机 Agent 目录，保持唯一真源）、[check_repo.py](./scripts/check_repo.py)（仓库体检与单测）。
- [anki-open-template/](./anki-open-template/README.md)：面向中文卡片的多题型 Anki 模板与 APKG 打包程序（可选 submodule，仅制卡时需要 `git submodule update --init`）。
- [personal/](./personal/README.md)：作者个人日常使用的全局 Agent 协作偏好副本（与学习方法论和工程测试完全解耦，外部用户无需加载）。

---

> 下面是一份自举示例——用敏捷学习模式写出的仓库本体 `v0` 起点笔记（原文完整保留）：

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

## 深入展开：什么是「敏捷学习（Agile Learning）」

上面这份 `v0` 展示了敏捷学习的起点形态。这里把整套「敏捷学习」模式展开讲透：它解决什么问题、每一版怎么推进、为什么把理解放进 git 仓库能彻底改变学习复杂机制的体验。

### 1. 为什么传统啃书和问 AI 学完就忘、越学越乱

学习操作系统、网络协议、编译原理、形式化验证、抽象代数这类**机制型主题**时，人真正需要的理解必须经得起四连追问：**它为什么存在？被什么矛盾逼出来？边界在哪里？改动其中一处会怎样？**

直接读教科书成品章或让 AI 一口气讲解，往往会同时踩进四个坑：
- **成品视角倒置因果**：教科书直接摆出演化了几十年的最终设计（例如红黑树五条公理、POSIX 进程三元组与 `umask`、TCP 拥塞状态机），读者只看到一排规则，看不出哪条是问题逼出来的必要结构，哪条只是工程取舍。
- **一次堆进过多陌生概念**：主干机制和边缘异常混在一起，大脑工作记忆迅速过载，看完只剩一堆模糊名词。
- **笔记只增不改、越写越僵**：线性记笔记只能往后追加，后来发现前半段理解有偏差或模型需要重构时无从下手；几个月后再看，既看不懂当时怎么推导的，也找不回卡壳点。
- **把「想通机制」和「背熟记号/术语」绑在一起**：一边刚在想协议该怎么防时钟漂移，一边还要顾忌每个词是不是教材标准写法、每个公式怎么打 LaTeX，思考流频繁被打断。

### 2. 核心思路：把「理解一个主题」当成软件项目逐版迭代

敏捷学习把一份 Markdown 笔记放进独立的 git 仓库，用版本演化来模拟机制本身的诞生过程：

1. **从真正最原始的 `v0` 起步**
   - 开动前先澄清学习目标与抽象层次（用 / 设计 / 实现），摸清直接前置知识的「熟 / 模糊 / 不了解」，再给 3–5 行「设计空间坐标」。
   - `v0` 刻意保持粗糙与最小化（几十行即可），只用学习者已有前提就能自然想到，绝不从成品规范里抠几条规则冒充起点。
   - 例如学 POSIX 权限，`v0` 只有 `owner / group / others` 与 `rwx` 九位模型；学计算机网络，`v0` 只有两台机器连一根理想铜线按固定时间槽发高低电平；学 C 形式化验证，`v0` 只有无循环函数的规约 `(P, Q)` 与逐路径符号代换。
2. **每版保持统一自洽的五段骨架**
   - `知识范围 → 动机 → 模型 → 缺口清单 → 概念覆盖审计`。
   - **工作区永远只留当前版完整模型**：改写时把新机制揉进整体，绝不在旧文末尾堆叠补丁，更不在正文里留「v1 改动记录」——全部历史演变由 git 提交记录承载。
   - **机制必要设计与可选假设明确分开**：凡是选择（如直接电平 vs 跳变编码、去中心化 git vs 集中式 svn、ISO C 立即 UB vs LLVM `poison` 延迟传播），都交代替代路线、各自服务的问题、取舍与边界。
3. **缺口清单是活的路线图，且永远「内在矛盾优先」**
   - 每版末尾只列从本版模型**真实撞出来**的缺口，并标明三类性质：
     - **内在矛盾**：照当前模型做就会与需求冲突或根本无法实现（如 `v0` 定长 `int` 最小值取负溢出、铜线长连零导致时钟漂移、公共 `/tmp` 目录任何人都可删别人文件）。永远优先解决内在矛盾。
     - **未 spec 清楚**：机制已提到但规则还没界定清（如信道的最高速率数学上限）。
     - **扩展需求**：由真实观察触发的新能力需求（如单向两机直连扩展到多机互连）。
   - 缺口被回答后移出清单，新暴露的问题加入清单；严禁把未出现过的后续章节模块提前打包罗列。
4. **每次迭代只解决一个缺口，提交信息固定写成「动机 → 机制」**
   - 翻开本仓库自带的 `posix-perms-notes` 真实提交记录，就能一眼看清整条心智演化链：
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
   - 任何时候想看最初的极简 `v0`，只需一条只读命令：
     ```bash
     git show 61f7b9a:guided-concept-learning/examples/posix-perms-notes/README.md
     ```
   - 中途发现表述歧义、记号省略或事实纠错，另做 `vN 澄清:` / `vN 修正:` / `vN 反思:` 提交——未来几个月重新打开这个仓库，只要看一眼 `git log` 和当前 `README.md`，就能迅速找回当时是如何一步步把整套系统推出来的。

### 3. `v1+` 的真实交互体验：共同建构、反谄媚逼问与延迟式术语校准

敏捷学习最能拉开体验差距的环节在 `v1` 之后的每一轮推进：

1. **先抛破裂场景，让你亲手修模型**：交付 `v0` 当轮只确认起点透明、不塞考题。从 `v1` 起，选定一条内在矛盾后，Agent 先只给出 5–10 行最小反例场景，让你用大白话或伪代码提出修法。
2. **有漏洞绝不硬夸，用单个反例逼出来**：比如证循环停机时你猜了「加计数器 `k++` 证明有上界 `U`」，Agent 绝不敷衍说「和标准答案等价」，会直接抛出一个内层循环次数从外部读入任意大非负整数的嵌套循环，问你还能不能提前写出常数 `U`，推动你自己撞出自然数无穷递降法与变体函数。
3. **原型期允许大白话，瓶颈时一次性校准标准术语**：推导物理层自同步时，你可以一路用「改变接收时钟」「连续 `k` 个平」「一个翻转」「连续 `k` 个平后插翻转」独立推出块编码和按需比特填充；Agent 后台静默记账，等词汇成为表达瓶颈或版本收尾时，一次端出完整的「你的说法 | 标准术语 | 精确含义」对照表清账（位同步、定时容限、游程长度、电平跳变、比特填充与去填充），之后版本统一沿用标准词。
4. **随时切回单次讲解处理支线盲区**：推进主线时突然撞上一个局部盲区（如 C99 `restrict`），可以临时切到模式一单次讲透，明白后无缝回到下一版迭代。

想看这段完整节奏如何实际运行，直接阅读 [guided-concept-learning/references/dialogue-examples.md](./guided-concept-learning/references/dialogue-examples.md)。

### 4. 如何无缝接到 Anki 长期记忆（版本绑定 + 防卡片腐烂）

理解通透之后，不必把整份笔记硬背下来；让卡组充当模型的**检查点**即可：
- **当前版模型是地图，卡组是检查点**：复习前先扫一眼当前版 `README.md`；某张卡忘了位置时直接回看模型里的动机链。
- **深度跟随版本**：不太重要的主题做到 `v0` 就停，卡片只考 `v0` 的核心动机与模型；核心主题做到里程碑版本，每张卡绑定仓库版本号与 commit，绝不考该版尚未引入的内容。
- **把痛点、模糊点与校准术语收进卡片**：真正卡过壳的直觉偏差、原型期集中校准出的易混标准术语（如「位同步相位校准」vs「改晶振频率」、「码元周期 $T_s$」vs「比特时间 $T_b$」），天然适合做成极简原子卡或紧凑的 `mindmap` 挖空串联卡；模型升级到新版后，对应旧卡逐张复审（保留更新引用 / 重做 / 作废），彻底防止卡组随着理解深入而腐烂。

---

## 开源协议

- 本仓库采用 [AGPL-3.0-or-later](./LICENSE) 开源协议。
- 子模块 `anki-open-template/` 保留其上游 [GPL-3.0-only](./anki-open-template/LICENSE) 协议。
- `socratic-tutor/` 衍生自 [janestreet/agent_skills](https://github.com/janestreet/agent_skills)（MIT License，Copyright (c) 2026 Jane Street Group, LLC），完整上游版权与许可声明保留在 [socratic-tutor/LICENSE.upstream.txt](./socratic-tutor/LICENSE.upstream.txt)；本仓库内的增量修改按 `AGPL-3.0-or-later` 发布。

## 仓库体检

```bash
python3 scripts/check_repo.py
```
