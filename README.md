# Agile Learning · 让 AI 陪你推导，把第一种解法留给你

[![CI](https://github.com/Fun10165/agile-learning-example/actions/workflows/ci.yml/badge.svg)](https://github.com/Fun10165/agile-learning-example/actions/workflows/ci.yml)

[安装](#安装) · [选择技能](#先试一句) · [看一份笔记的八个版本](docs/learning-by-revision.md) · [阅读设计思想](https://github.com/Fun10165/agent-era-learning)

**敏捷学习（Agile Learning）** 从一个你已经能解释的例子出发。每当原来的办法遇到困难，就解决一个新问题，把修正写回同一份笔记。五个技能共同约定了一个分工：AI 可以找反例、核对推理、整理笔记；你想自己推导时，它要在给出解法之前停下来。

## 试试看：先别告诉我算法的名字

> **你**：一条直街上要设两个取件点，每户去较近的那个。目标是让各户到取件点的距离平方之和尽量小。只有一个点时，我知道选各户位置的平均值。两个点该怎么选？先让我试试。
>
> **助手**：假如我先随便放好两个取件点，现在你能确定什么？

这一轮就停在这里。下面是一种可能的对话。

<details>
<summary>展开看：怎样从已经会的一步，自己推到一个算法</summary>

> **你**：每户都去近的那个点，这样就分成了两组。每组只有一个取件点，我又会算了！
>
> **助手**：把两个点移到各组的平均位置后，原来的分组还合适吗？

把四户人家的位置记为 `0、2、3、9`，先把取件点放在 `0、5`。住在 `3` 的那户会去 `5`。按这次分组计算，两个点分别移到 `1、6`，那户现在离 `1` 更近了。

于是有理由**重新分组，再重新计算平均位置**。在两组都非空时，反复做这两步，就是求解 k 均值聚类问题的一种经典方法（Lloyd 算法）。它不保证找到全局最优解。名字放在这里，你已经有了理解每一步的理由。

如果你提出「街上只有十个允许设置取件点的位置，逐对试一遍就好」，助手应当先确认这个限制。候选位置有限时，穷举确实可以找到最优的一对；平均位置反而未必允许设置取件点。

</details>

## 原则怎样改变助手的下一句话

| 原则 | 助手具体做什么 |
|---|---|
| 渐进性 | 你已经会算一个点，就从这里继续。后一问依赖你的答案时，先等你回答。每版笔记都能单独读懂，修改理由留在版本历史里。 |
| 创造力 | 先检验你的方案能解决什么，再比较教材方案。若有漏洞，给一个能暴露漏洞的例子；若只是约束不同，就说明各自适用的条件。 |
| 保护推导时的专注 | 你可以先用日常语言或伪代码表达。助手引入新术语时先定义；你的措辞不影响推理时，等这一段想完再统一核对。 |
| 让复习跟得上理解 | 分开检查能否独立推导、能否脱稿说出。用分版笔记制卡时，每张卡注明来自哪一版，只考那一版已经讲清的判断。 |

想看实际材料，可以从[第一份起点笔记](guided-concept-learning/examples/first-note.md)或[学习者自己提出另一种溢出处理方案的对话](guided-concept-learning/references/dialogue-examples.md)开始。只查一个词时，直接问就好。

## 先试一句

> 我会查页表，但解释不清缺页后为什么要重试原指令。请沿着一次读取讲，最后换一个条件让我判断。先不制卡。

这次对话只需要一个例子和一次理解检查。想自己推导，可以补一句「先给我一个现有办法解释不了的现象，等我提出办法」。想直接看推导，就说「直接讲」。

| 我想做什么 | 可以这样说 | 对应技能 |
|---|---|---|
| 排学习顺序 | 先只列章节，正文以后再讲。 | [课程目录](guided-course-outline/SKILL.md) |
| 理解概念 | 带我学这一节，从我已经会的部分往下讲。 | [概念讲解](guided-concept-learning/SKILL.md) |
| 自己推导 | 只提问，一次一个问题，先别告诉我答案。 | [苏格拉底辅导](socratic-tutor/SKILL.md) |
| 闭卷练习 | 给我一道能检查推理过程的题，我求助时再提示。 | [刻意练习](deliberate-practice/SKILL.md) |
| 整理复习卡 | 核对这一节的重点和旧卡，把逐卡审计后的草稿给我看。 | [Anki 制卡](rigorous-anki-card-authoring/SKILL.md) |

这些入口可以单独使用。从讲解转到练习或制卡，都需要你明确提出。制卡先看草稿，只有你同意具体小节和草稿版本后才会制作。

## 安装

需要 Git、[uv](https://docs.astral.sh/uv/getting-started/installation/) 和支持技能目录的助手。安装脚本只用 Python 标准库，直接用 `uv run` 执行。普通学习无须安装 Anki 或桌面工具。

```bash
git clone https://github.com/Fun10165/agile-learning-example.git
cd agile-learning-example
uv run scripts/link_skills.py --target ~/.omp/agent/skills
```

最后一行以 OMP 为例，只预览，不写入。使用其他助手时，把 `--target` 后的路径换成下方对应的目录。确认预览后，选择一条命令安装。

**OMP** · 手动安装到[用户级技能目录](https://github.com/can1357/oh-my-pi/blob/main/site/src/routes/docs/pages/skills.mdx) `~/.omp/agent/skills/`。`managed-skills/` 留给 OMP 自动学习的技能。

```bash
uv run scripts/link_skills.py --target ~/.omp/agent/skills --apply
```

**Claude Code**

```bash
uv run scripts/link_skills.py --target ~/.claude/skills --apply
```

**Codex**

```bash
uv run scripts/link_skills.py --target ~/.codex/skills --apply
```

**Antigravity (agy)**

```bash
uv run scripts/link_skills.py --target ~/.gemini/config/skills --apply
```

[安装脚本](scripts/link_skills.py)建立符号链接，请保留本地仓库。已有同名普通文件或目录会先备份，同名旧链接会重新指向这里。只安装讲解技能时，给预览和安装命令都加上 `--skill guided-concept-learning`。同时安装到多个目录时，可以重复指定 `--target`。

也可以用平台提供的导入功能，或复制所需的整个技能目录，包括它的 `references/` 和 `examples/`（若有）。单独复制 [SKILL.md](guided-concept-learning/SKILL.md) 可以阅读和试用基本指令；跨技能切换还需要相应的技能。

## 示例与工具

- **想看完整对话**：[多轮讲解与常见问题](guided-concept-learning/references/dialogue-examples.md) · [讲解正反例](guided-concept-learning/references/quality-examples.md)。
- **想看笔记如何改进**：[逐版推导指南](docs/learning-by-revision.md) · [第一版笔记原文](guided-concept-learning/examples/first-note.md) · [文件权限案例](guided-concept-learning/examples/posix-perms-notes/README.md)。
- **想做复习卡**：[卡片示例](rigorous-anki-card-authoring/references/card-examples.md) · [审计模板](rigorous-anki-card-authoring/references/audit-template.md)。[格式检查](scripts/lint_cards.py)核对长度和变体；[覆盖检查](scripts/lint_coverage.py)核对必考项、纠偏项、对比与双向题型；[复习记录审计](scripts/anki_leech_audit.py)只读查找反复遗忘或用时长的卡片。
- **需要配套模板**：克隆时加 `--recurse-submodules`，或在已有仓库运行 `git submodule update --init`。[Anki 模板](anki-open-template/README.md)附预构建前端，使用模板无须 Node.js；支持填空题变体、随机单挖空、公式判分和来源回看。制卡项目的构建命令以该项目说明为准。
- **只想读方法**：[学习方法与案例](https://github.com/Fun10165/agent-era-learning)可独立阅读。[macOS 工作台](https://github.com/Fun10165/learning-workbench)提供划词和截图查询。[个人偏好备份](personal/README.md)不参与安装。

维护者可从根目录的 [仓库检查](scripts/check_repo.py) 运行结构、链接、许可证和现有测试检查。技能目录保持在仓库顶层，配套材料随各自的技能分发。

---

## 开源协议

- 本仓库采用 [AGPL-3.0-or-later](./LICENSE) 开源协议。
- 子模块 `anki-open-template/` 保留其上游 [GPL-3.0-only](./anki-open-template/LICENSE) 协议。
- `socratic-tutor/` 衍生自 [janestreet/agent_skills](https://github.com/janestreet/agent_skills)（MIT License，Copyright (c) 2026 Jane Street Group, LLC），完整上游版权与许可声明保留在 [socratic-tutor/LICENSE.upstream.txt](./socratic-tutor/LICENSE.upstream.txt)；本仓库内的增量修改按 `AGPL-3.0-or-later` 发布。

## 仓库校验

```bash
uv run scripts/check_repo.py
```
