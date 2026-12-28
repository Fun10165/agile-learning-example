# Agile Learning Example · 学习技能

[![CI](https://github.com/Fun10165/agile-learning-example/actions/workflows/ci.yml/badge.svg)](https://github.com/Fun10165/agile-learning-example/actions/workflows/ci.yml)

这五个技能让学习助手按你的目的工作。你可以让它讲清一个机制、只在卡住时提示，或把已经理解但容易忘的内容整理成 Anki 复习卡。**只想查一个词时，直接问就好。**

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

需要 Git、Python 3 和支持技能目录的助手。普通学习无须安装 Anki 或桌面工具。在本地终端执行：

```bash
git clone https://github.com/Fun10165/agile-learning-example.git
cd agile-learning-example
python3 scripts/link_skills.py --target ~/.claude/skills
```

最后一行只预览。把 `--target` 后的目录替换成你使用的助手目录。确认预览后，在下列命令中**选择一行**执行：

```bash
python3 scripts/link_skills.py --target ~/.claude/skills --apply            # Claude Code
python3 scripts/link_skills.py --target ~/.codex/skills --apply             # Codex
python3 scripts/link_skills.py --target ~/.gemini/config/skills --apply     # Antigravity (agy)
python3 scripts/link_skills.py --target ~/.omp/agent/managed-skills --apply # OMP
```

[安装脚本](scripts/link_skills.py)建立符号链接，请保留本地仓库。已有同名普通文件或目录会先备份，同名旧链接会重新指向这里。只安装讲解技能时，给预览和安装命令都加上 `--skill guided-concept-learning`。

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
python3 scripts/check_repo.py
```
