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

## 目录

- [guided-concept-learning/](./guided-concept-learning/SKILL.md)：教一个概念怎么讲清楚、怎么按版本迭代（含 [quality-examples.md](./guided-concept-learning/references/quality-examples.md) 严格度样例与 [dialogue-examples.md](./guided-concept-learning/references/dialogue-examples.md) 完整多轮对话范例及反模式对照），本页这份笔记就是它的起点示例。
- [guided-course-outline/](./guided-course-outline/SKILL.md)：给一个主题排出学习顺序，只给章名与节名，再交给前一个 skill 逐节展开。
- [rigorous-anki-card-authoring/](./rigorous-anki-card-authoring/SKILL.md)：把学过的内容做成逐张审计、经批准后才出包的 Anki 卡组（含 [card-examples.md](./rigorous-anki-card-authoring/references/card-examples.md) 正反例）。
- [socratic-tutor/](./socratic-tutor/SKILL.md)：带抽象层锁定与遇阻熔断规则的苏格拉底追问式教学（基于 Jane Street 开源版修改，上游 MIT 许可见 [LICENSE.upstream.txt](./socratic-tutor/LICENSE.upstream.txt)）。
- `scripts/`：确定性门禁与工具——[lint_cards.py](./scripts/lint_cards.py)（Anki 卡片格式与最小信息检查）、[link_skills.py](./scripts/link_skills.py)（软链到本机 Agent 目录，保持唯一真源）、[check_repo.py](./scripts/check_repo.py)（仓库体检与单测）。
- [RULES.md](./RULES.md)、[AGENTS.md](./AGENTS.md)：作者的 agent 使用偏好，可选择性试用。
- [anki-open-template/](./anki-open-template/README.md)：面向中文卡片的多题型 Anki 模板与 APKG 打包程序（可选 submodule，仅制卡时需要 `git submodule update --init`）。

## 怎么选用（按轻重分两条路线）

### 路线 A：只要纯 Skills（轻量、跨平台、1 分钟上手）

适合只想在 Claude Code / Codex / Antigravity / OMP / Cursor 里直接用这 4 套学习提示词、**不想装任何桌面工具或拉子模块**的同学：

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

> 连仓库都不想 clone 时，直接复制 [guided-concept-learning/SKILL.md](./guided-concept-learning/SKILL.md)（顺手参考 [dialogue-examples.md](./guided-concept-learning/references/dialogue-examples.md)）发给你的 AI 就能立刻体验。

### 路线 B：需要 Anki 制卡模板，或想要完整 macOS 自动化工作台

- **仅额外需要 Anki 多题型模板**：克隆时加 `--recurse-submodules`（或在已克隆目录执行 `git submodule update --init`），模板已自带构建好的 `front.html` / `back.html` / `styles.css`，出卡前跑 `python3 scripts/lint_cards.py cards.json`。
- **想要 macOS 同款全自动工作台**（`右⌘+L/K/J` 全局划词与框选截图秒出轻线、后台并行搜一手资料、搁置仓 `resume` 热启动、P0/P1 双牌组自动导 Anki、MarginNote 5 只读桥接）：配套使用 [Fun10165/learning-workbench](https://github.com/Fun10165/learning-workbench)。

## 开源协议

- 本仓库采用 [AGPL-3.0-or-later](./LICENSE) 开源协议。
- 子模块 `anki-open-template/` 保留其上游 [GPL-3.0-only](./anki-open-template/LICENSE) 协议。
- `socratic-tutor/` 衍生自 [janestreet/agent_skills](https://github.com/janestreet/agent_skills)（MIT License，Copyright (c) 2026 Jane Street Group, LLC），完整上游版权与许可声明保留在 [socratic-tutor/LICENSE.upstream.txt](./socratic-tutor/LICENSE.upstream.txt)；本仓库内的增量修改按 `AGPL-3.0-or-later` 发布。

## 仓库体检

```bash
python3 scripts/check_repo.py
```
