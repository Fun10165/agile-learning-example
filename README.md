# Agile Learning Example

[![CI](https://github.com/Fun10165/agile-learning-example/actions/workflows/ci.yml/badge.svg)](https://github.com/Fun10165/agile-learning-example/actions/workflows/ci.yml)

一套面向 AI 的学习方法论 Skills，用于复杂概念的渐进式推导、版本化笔记沉淀与 Anki 间隔重复制卡。

---

## 核心特点

### 1. 反例驱动的渐进推导

常规 AI 讲解往往直接给出教科书里的最终规则。读完容易产生熟悉感，遇到新场景依然难以推导。

本工作流从学习者已掌握的前置知识出发，先建立一个最小起点模型（`v0`）。

后续每推进一版，AI 先给出旧模型失效的具体反例，由学习者尝试修正。若修正方案存在漏洞，或与通行方法有本质差异，AI 不做无根据的肯定，也不直接给出结论。它通过苏格拉底式追问提供新反例，引导学习者自行发现并补全。

### 2. 机制理解与术语记忆分离

在构建初始模型阶段，学习者可以直接使用日常语言，无需顾虑标准名词或公式记号。例如暂且把「游程长度」称作「连续 k 个平」，把「位同步」称作「重置接收时钟」。

AI 不会在推导中途频繁打断，只在后台记录这些表述差异。

当非规范表述引发歧义、影响继续表达，或当前版本收尾时，AI 主动一次性列出全部对照，将日常说法校准为标准术语。这些标准术语和易混概念随后交由 Anki，通过间隔重复巩固记忆。

### 3. 轻重分层架构

深度理解与日常速查采用不同路径，无需对每个问题都运行重流程。

- **日常快速查询**：可配合 macOS 工作台 [learning-workbench](https://github.com/Fun10165/learning-workbench)，通过全局快捷键划词或截图，弹出窗口获取简明解答。
- **双模式按需切换**：同一主题内支持「单次讲解」与「敏捷学习」互切。内容简单时直接采用单次讲解，遇到复杂机制再转入版本迭代。
- **按需制卡与刻意练习**：仅将真实盲区、易混点与标准术语制成 Anki 卡片；需要脱离 AI 独立解题、打 CTF 或做前沿决策时，显式切入双轨刻意练习（不代工、分级提示、客观环境验证）。

---

## 快速开始

### 路线 A：仅使用 Skills（跨平台，1 分钟）

无需桌面工具与 Anki 模板，普通克隆即可：

```bash
git clone https://github.com/Fun10165/agile-learning-example.git
cd agile-learning-example

# 按使用的 Agent 选择一行（省略 --apply 可先预览）：
python3 scripts/link_skills.py --target ~/.claude/skills --apply            # Claude Code
python3 scripts/link_skills.py --target ~/.codex/skills --apply             # Codex
python3 scripts/link_skills.py --target ~/.gemini/config/skills --apply     # Antigravity (agy)
python3 scripts/link_skills.py --target ~/.omp/agent/managed-skills --apply # OMP
```

如需单独安装某一个 skill，追加 `--skill guided-concept-learning` 即可。

不克隆仓库时，可将本仓库地址提供给支持外部 Skills 导入的平台（如 Gemini），或直接复制 [guided-concept-learning/SKILL.md](./guided-concept-learning/SKILL.md) 使用。

### 路线 B：配合 Anki 模板或 macOS 工作台

- **Anki 多题型模板**：克隆时附加 `--recurse-submodules`，或在已有目录运行 `git submodule update --init`。模板已包含预构建的前端文件，无需 Node.js，支持 `fill` 卡变体题干（`extra.variants`）、SuperMemo 式随机单挖空（`extra.cloze_mode: "random_one"`）、公式宽容判分与原讲稿溯源面板（`extra.source`）。
- **macOS 自动化工作台**：配合 [Fun10165/learning-workbench](https://github.com/Fun10165/learning-workbench) 使用。
- **方法论白皮书与案例集**：完整理论脉络与实战复盘见 [Fun10165/agent-era-learning](https://github.com/Fun10165/agent-era-learning)。

---

## 仓库结构

- [guided-concept-learning/](./guided-concept-learning/SKILL.md)：核心概念讲解与敏捷学习工作流，附 [多轮对话范例与反模式对照](./guided-concept-learning/references/dialogue-examples.md) 及 [POSIX 权限演化实例](./guided-concept-learning/examples/posix-perms-notes/README.md)。
- [guided-course-outline/](./guided-course-outline/SKILL.md)：按依赖顺序生成主题章节目录。
- [socratic-tutor/](./socratic-tutor/SKILL.md)：苏格拉底追问与摸底探针（衍生自 Jane Street 开源版，见 [LICENSE.upstream.txt](./socratic-tutor/LICENSE.upstream.txt)）。
- [deliberate-practice/](./deliberate-practice/SKILL.md)：面向无 AI 拐杖场景的刻意练习契约（v0 迭代中：范围收窄、禁代工、最小提示、思维定势变式复验与退场规则）。
- [rigorous-anki-card-authoring/](./rigorous-anki-card-authoring/SKILL.md)：逐张审计、确认后出包的 Anki 制卡工作流，附 [正反例卡片](./rigorous-anki-card-authoring/references/card-examples.md)。
- `scripts/`：确定性校验与审计脚本——卡片格式/长度/变体校验 [lint_cards.py](./scripts/lint_cards.py)、词表到卡片覆盖/对比/双向/反单一题型门禁 [lint_coverage.py](./scripts/lint_coverage.py)、只读 Anki SQLite 水蛭与高摩擦审计 [anki_leech_audit.py](./scripts/anki_leech_audit.py)、软链工具 [link_skills.py](./scripts/link_skills.py) 与仓库检查 [check_repo.py](./scripts/check_repo.py)。
- [anki-open-template/](./anki-open-template/README.md)：多题型中文 Anki 卡片模板（可选子模块，含变体题干、`random_one` 随机单挖空与来源回跳）。
- [personal/](./personal/README.md)：作者个人的通用 Agent 偏好备份，与上述学习方法无关，外部用户无需加载。

---

> 以下是本仓库采用敏捷学习模式编写的起点笔记（原文完整保留）：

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

## 敏捷学习（Agile Learning）详解

### 传统学习路径的局限

学习操作系统、网络协议、编译原理、形式化验证这类机制型主题，单纯记忆结论很难迁移。

真正的掌握需要回答四个问题：该机制为什么存在、由什么矛盾引出、适用边界在哪里、修改其中一处会产生什么后果。

教科书与单次长篇讲解通常直接呈现演化多年的最终设计。规则并列在一起，难以区分哪些属于需求决定的必要结构，哪些属于特定场景下的工程取舍。

线性长笔记也存在维护困难。随着理解加深，前半部分难以重构，只能向末尾持续追加。隔一段时间重读时，已经很难还原当初的推导脉络。

### 基于 Git 的版本迭代模型

敏捷学习将单一 Markdown 笔记放入 Git 仓库，按版本重演机制的演化过程。

**设计空间定位**：进入内部机制前，先明确同类方案各自适用的约束条件。例如外存索引采用 B+ 树，内存读多写少采用 AVL 树，内存高频改写采用红黑树。先建立适用范围的对照，再展开内部结构。

**最小起点（`v0`）**：起点模型刻意保持简单，仅依赖学习者已掌握的前提即可自然构造，禁止从成品规范中删减条款来冒充起点。
- POSIX 权限系统的 `v0` 仅为 `owner/group/others` 与 `rwx` 九位模型。
- 计算机网络的 `v0` 仅为两台主机通过理想导线传输高低电平。
- C 语言形式化验证的 `v0` 仅为无循环函数的规约与逐路径符号代换。

**单缺口驱动演进**：当前模型无法处理的情形记入末尾的「缺口清单」，优先解决内在矛盾。每一版只解决一个缺口，提交信息统一采用「动机 → 机制」格式。

**工作区单版本自洽**：升级到新版时，将新机制融入全文重写，不在文末堆砌补丁。所有历史版本由 Git 保存，工作区始终保持一份完整、自洽的当前笔记。

### 演化示例：POSIX 权限系统（`v0 → v7`）

仓库自带的 `posix-perms-notes` 保留了完整的演化提交记录：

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

如需查阅最初的 `v0` 全文，可直接对首条提交执行只读查看：

```bash
git show 61f7b9a:guided-concept-learning/examples/posix-perms-notes/README.md
```

间隔数月重新打开仓库时，查阅提交历史与最新版笔记，即可快速恢复完整上下文。

### 交互推进机制

交付 `v0` 当轮仅确认起点是否清晰，不附加测验题。

从 `v1` 起，选定一个缺口后，AI 先给出旧模型失效的具体场景，由学习者用自然语言或伪代码提出修正方案。

若方案存在漏洞，AI 不做表面肯定，也不提前给出标准解法。它通过单个针对性反例引导学习者自行修补，最后再结合业界通行方案写入新版。真实学习会话中，学习者以此方式逐步推导出 LLVM 毒值（`poison`）语义、循环终止性的无穷递降法，以及物理层的块编码与比特填充。

推导期间允许使用非规范表述。一旦词汇成为表达瓶颈或本版收尾，AI 一次性集中校准此前积累的全部标准术语。

推进主线时若遇到局部知识盲区（例如 C99 `restrict`），可随时切换至「单次讲解」弄清该概念，再返回版本迭代。

完整多轮对话范例见 [dialogue-examples.md](./guided-concept-learning/references/dialogue-examples.md)。

### 与 Anki 间隔重复的衔接

理解机制后，无需通篇背诵笔记。当前版本笔记用于建立整体结构，Anki 卡片仅覆盖关键检索点。

- **版本绑定**：每张卡片记录来源版本号与提交哈希，不考察当前版本尚未引入的内容。次要主题在 `v0` 即可收尾并制卡。
- **精选制卡范围**：重点覆盖三类内容——真实盲区与判断失误、尚不熟练的关联概念组，以及集中校准后的领域标准术语。单批 15 张以上通过 `lint_coverage.py` 防止 100% 单空单一题型，结合对比卡、`extra.variants` 与 `extra.cloze_mode: "random_one"` 保持多角度检索。
- **水蛭定期审计与随版本维护**：定期运行 `python3 scripts/anki_leech_audit.py --deck <牌组名>` 定位搁置/高重来/高耗时水蛭卡，先补懂机制再拆卡重写；笔记更新至新版后，逐张复审旧卡片，机制未变则更新版本引用，机制改写则重制，机制废弃则移除。

---

## 开源协议

- 本仓库采用 [AGPL-3.0-or-later](./LICENSE) 开源协议。
- 子模块 `anki-open-template/` 保留其上游 [GPL-3.0-only](./anki-open-template/LICENSE) 协议。
- `socratic-tutor/` 衍生自 [janestreet/agent_skills](https://github.com/janestreet/agent_skills)（MIT License，Copyright (c) 2026 Jane Street Group, LLC），完整上游版权与许可声明保留在 [socratic-tutor/LICENSE.upstream.txt](./socratic-tutor/LICENSE.upstream.txt)；本仓库内的增量修改按 `AGPL-3.0-or-later` 发布。

## 仓库校验

```bash
python3 scripts/check_repo.py
```
