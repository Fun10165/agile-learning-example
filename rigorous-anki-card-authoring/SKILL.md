---
name: rigorous-anki-card-authoring
description: "Use when the user explicitly asks for carefully audited, iteratively designed Anki cards from study material or a versioned topic model built with the guided-concept-learning agile mode, with explicit concept coverage, prerequisite bridges, source grounding, per-card seven-principle audits, and approval before repository or APKG changes. Each card binds to a source version and follows its depth. Never start card production automatically after a lesson."
---

> **【受保护 · 禁止随意修改】** 本文件是经用户确认的原版工作流。任何修改（包括通过 manage_skill / learn 重写、压缩、替换）都必须先获得用户明确批准；未经批准禁止改动。2026-07-31 用户回滚了一次未经批准的重写，历史版本见 git。

# Rigorous Anki Card Authoring

Design a small, coherent section of cards, prove their quality in text, and obtain the user's explicit approval before implementing them. Cards can be sourced from external study material or from a version of a topic model built with the `guided-concept-learning` agile mode (see 与敏捷学习联动 below). Use this workflow whenever a deck needs explicit coverage, per-card audits, and approval; do not use it merely to produce a quick un-audited batch.

## 何时开始

- **直接委托**：用户交来现成材料、旧卡或指定的已有版本并明确要制卡，先规划一个自然小节。无须先上课，不推定学习者已经掌握。委托只授权文本草稿和审计。
- **从当前讲解进入**：用户明确要制卡，且选定的理解检查已无提示通过。只选对答案可以证明辨认，不能代替独立解释、解题或脱稿回忆。若目标要求解释，先请学习者不看选项说清依据；指定了母题就要通过该母题。已独立解释、只忘了一个名称时，保留理解证据，把名称列为待回忆候选。当前起点版（`v0`）刚交付、主动跳过或仅在提示后改对，都保留为未验或待复验，不能改称外部委托绕过检查。
- **只整理复习重点**：按[讲解中的收尾规则](../guided-concept-learning/SKILL.md)区分理解、回忆和待验证事项；不自动起草或投递。确认的误解和必考项继续保留，单凭忘词不判为理解错误。

## Non-negotiable boundary

Work in two phases:

1. **Text planning and audit:** inspect the source, inventory the section, draft every card completely, self-correct, and show the audited plan.
2. **Repository/APKG implementation:** only after the audited plan has passed all checks **and the user explicitly confirms that section and draft version**.

Before that confirmation, do not edit or create generation scripts, insert card data into repository scripts, write or edit card data in a repository, run packaging, create/overwrite an APKG, import or sync cards into Anki, enqueue cards for review, delete or rewrite existing cards, or reset review history. An initial request to "make cards" or "produce an APKG" is not approval of drafts the user has not yet seen. Silence is not approval. Approval covers only the named section or version and the exact draft version shown; it never extends to later sections, other versions, re-review conclusions, or later substance edits. If later feedback changes card substance, re-run the audits and obtain confirmation again before implementation. A routine re-review after a model version update also produces only a plan; it never edits cards automatically.

Never plan many sections or a very large card batch at once. Select one natural section and a reviewable number of cards; finish its plan, audit, confirmation, and implementation before moving to the next section.

## 与敏捷学习联动（Agile-learning linkage）

本 skill 可以从「版本化模型」取材：来源是 `guided-concept-learning` 敏捷模式产出的某个主题仓库的某一个版本。工作单位随之从「材料的一节」换成「一个版本」；下文工作流程里的「一节」（section）在联动场景中读作「该版模型（或其中一段）」。

### 版本绑定

- 每张卡的规划元数据 MUST 记录来源版本：仓库、版本号（`v0`..`vN`）与 commit，以及它考察该版模型的哪一节。
- 卡面与预期答案 MUST 能从该版模型推出；MUST NOT 考察该版模型未包含的内容（与敏捷模式的「不抢跑」同一条纪律）。
- 连接性（原则 5）的链条，就是该版记录下来的动机链：`前置 → 线索/条件 → 推断或关系 → 目标答案 → 后果/用途`。

### 深度跟随版本

- 选取要长期保留的深度。次要主题可以只到 `v0`，仅考它的动机和核心机制；重要主题可选里程碑版本或当前版本。带学的 `v0` 交付当轮只确认起点，不出题、不评估制卡。之后按「何时开始」决定是否继续。外部材料没有版本号时不补造。
- **术语校准结果必须纳入候选**。再按入口和学习目标决定是否制卡。会妨碍推理或读题的术语对（如「改晶振频率」与「位同步相位校准」、码元周期 $T_s$ 与比特时间 $T_b$）可做辨析卡；只有两个方向都需要独立回忆时才做双向卡。同组术语可在解释里串联，每次只考一个判断。
- 逐项检查该版已有的判定规则、关键术语、动机、机制、边界与失效条件。没有纳入模型的实现差异或业务细节不考。若有必考项超出该版，明确报告缺口，不能提前引入、降低优先级或把缺口计作已覆盖。选定范围内仍须满足覆盖要求。

### 版本演进的卡组维护

在已有的版本化制卡委托中，确认新版本后，逐张复审来源已被取代的旧卡。只产出处理清单，不自动修改、删除或重新打包。单纯学习新版本时，保留待复审的范围，不自动开启制卡。

- 机制在新版里原样保留 → 列入保留清单，并提出更新版本引用的改动；
- 机制被改写 → 列入重做清单，补齐完整草稿与逐卡审计后再请求确认；
- 机制消失 → 列入作废清单并写明依据。

更新版本引用、重做、停用或删除，都要列明受影响的卡片和具体操作并单独获得授权。批准新卡不包含改动旧卡。原文有实质变化时，重新审计并确认修订后的草稿。

复习时先按目标尝试回忆。若想不起某张卡对应的机制，再打开当前笔记，看它解决的问题和位置。刚看过笔记后的回答只作为热身。

## The seven principles

Apply every principle to every card. A later principle never excuses violating Principles 1 or 2.

### 1. Context independence

- A card must remain understandable when shown alone, out of source order and without neighboring cards.
- Keep a compact domain label in the source prompt and each independently displayed variant, e.g. `[TCP 拥塞控制]` for an ambiguous “窗口”. Omit administrative detail from the sentence; retain every condition needed to grade the card alone.
- Name the observable action and relevant actor with already taught terms. Avoid private stage names such as “the second save”. If both an abstract operation and a machine instruction would fit, specify the model and which level to recall. A knowledgeable reviewer must be able to identify one unambiguous grading target.
- Make time, version, jurisdiction, model, or source scope explicit whenever it changes the answer.

### 2. Minimum information

- Test one retrievable fact or one indivisible reasoning step per card. Each QA card asks for one fact and expects one short answer. If a learner could get one part right and another wrong, separate those judgments **before** deciding which deserve cards.
- Never turn an enumeration into either a list to recite or an automatic card per line. For each retained item, use its distinctive role, trigger, contrast, consequence, or example as the cue.
- Keep prompts and expected answers short. Put optional explanation outside the tested answer.
- Use the user's explicitly preferred language; otherwise follow the language used by the user or source. For Chinese users or source material, write concise, natural Chinese instead of unnecessary English labels, boilerplate, or verbose translated prose.
- Preserve canonical technical English, code, and symbols. Introduce an English term once in parentheses only when it improves precision or future recognition; do not make every term bilingual.
- Keep fronts, answers and notes compact on mobile. Prefer the shortest readable form: a plain question for one fact, one hidden table cell for a contrast, short lines with one missing action for a sequence, or a marked instant for a concurrent trace. Avoid needless line breaks and repeated labels. Use only layouts supported by the target deck.
- Split multi-clause and multi-fact answers. If an answer contains "and", a semicolon, several bullets, or several independent grading units, assume it needs splitting unless those parts form one indivisible relation.
- Prefer an image or image occlusion when spatial, visual, anatomical, diagrammatic, or appearance-based recognition is the actual learning objective.
- Avoid true/false framing: it encourages recognition and guessing rather than precise recall.
- Never make a card broad merely to reduce card count.

### 3. Grounding

- Ground every falsifiable claim that is not a high-confidence formal fact.
- Record a usable source (author/organization and title, with URL, section, page, or other locator when available) and a time marker appropriate to the claim (publication/update date, version, effective period, or access date).
- Tie the source and time marker to the exact claim; do not attach a generic bibliography that leaves provenance ambiguous.
- Formal definitions, proved mathematics, and similarly stable high-confidence facts may omit repetitive citations, but uncertainty about stability means the claim must be grounded.
- Do not convert an unsupported source statement into a stronger or timeless claim.

### 4. Importance

- Assign each planned card an explicit 4-tier priority level with a one-line reason:
  - `P0-纠偏` (`priority::p0_misconception`): a confirmed misunderstanding, including a wrong rule exposed on the very first independent attempt. No recurrence required. Link the specific error and protect against relapse with distinct retrieval cues. A guess, ambiguous wording, typo, or hint alone does not establish a misconception.
  - `P1-必考核心` (`priority::p1_exam_core`): required exam/core mechanisms; coverage MUST be 100% with zero omissions.
  - `P2-完整并集` (`priority::p2_union`): secondary completeness items from multi-source union.
  - `P3-拓展视野` (`priority::p3_extension`): optional extensions; lowest priority.
- Cover **every** confirmed `P0` and required `P1` judgment. If both apply, use `P0` and retain the exam-coverage link. Evidence of the same mistake in multiple exercises does not justify duplicate cards.
- Keep first-pass independent successes lean. Include a lower-priority target only for a specific lasting need, such as a missing prerequisite, a consequential distinction or a gap in the reasoning. Screen candidates in §2 of the section workflow.
- Priority is conveyed via native Anki tags (`priority::p0_misconception` / `priority::p1_exam_core` / `priority::p2_union` / `priority::p3_extension`) so badges render cross-platform without adding a 10th field to the 9-field card schema. When `extra.priority` is used, it MUST use the same full tier names (`p0_misconception` / `p1_exam_core` / `p2_union` / `p3_extension`), never short aliases such as `p0` or `p1`; `lint_coverage.py` recognizes only these full names.
- **Learning-order invariant**: priority controls visual badges, `P0` relapse protection, and filtered review—NEVER the default card sequence. Cards in a section MUST be ordered strictly along the prerequisite/logical learning flow so new cards build a coherent mental model before hitting `P0` pitfalls.

### 5. Connectivity

- Connect each target to its prerequisites and motivation: what must already be known, why the fact matters, and where it is used.
- State the logic chain for every card. A useful shape is `prerequisite → cue/condition → inference or relation → target answer → consequence/use`.
- Inspect adjacent chains for gaps. Do not use a term before it is defined; if a learner must silently supply a concept or a nontrivial inference, add a concise explanation or an atomic prerequisite/bridge card.
- Prefer cards that create meaningful retrieval paths rather than isolated trivia, while keeping each card independently understandable and atomic.

### 6. Cloze preference

- Prefer cloze when it removes boilerplate question wording and leaves a natural, unambiguous sentence.
- Cloze only the smallest meaningful answer span and retain enough domain context for unique recall.
- Do not use cloze to hide several independent facts, an entire list, or so much text that the learner can answer from grammar or sentence shape alone.
- Use QA, choice, image, or another form when cloze would weaken judging, understanding, or cue quality.

### 7. Controlled redundancy

- Add a variant only if it changes how the learner retrieves the **same** judgment (e.g. infer a consequence from a condition, then diagnose that condition from its consequence). Each presentation must stand alone and have one grading target. Use separate cards when the directions need independent scheduling.
- For reversible translation, test both `A → B` and `B → A` only when both directions matter and each has a unique answer.
- For reasoning, separate cues and intermediate steps when they are independently useful or too long to remain implicit.
- Prevent single-cloze monoculture and single-stem rigidity: combine atomic clozes with contrast QA/choice cards, reversible pairs, structured `extra.variants` (`{ question, answer?, options?, notes? }` so variants test genuinely distinct retrieval routes rather than hollow paraphrasing), and SuperMemo-style `extra.cloze_mode: "random_one"`. On priority-tagged batches (`>= 8` `P0`/`P1` cards), at least 80% of `P0`/`P1` cards MUST carry `>= 2` retrieval variants, and every `P0` card MUST carry `>= 3` retrieval combinations (mechanically enforced by `lint_coverage.py`). Meeting these floors never replaces independent re-verification of understanding.
- **FSRS single-memory-trace boundary (anti-stuffing rule)**: because Anki/FSRS tracks only ONE stability per card, ALL variants inside one note MUST probe the **same single underlying fact, causal chain, or contrast pair** (different angles, concrete instances, or reverse cues of one memory trace). NEVER stuff an independent sub-fact, separate branch, or separate prerequisite into `extra.variants` where passing Variant A could silently starve and decay Variant B—split independent facts into their own atomic cards.
- **Threshold conflict gate**: when required thresholds (variant floors, 100% `P0`/`P1` coverage, or a priority gate) cannot be satisfied together with standalone context, single-objective wording, or the single-memory-trace boundary, block the batch and report the conflict explicitly. Do not fabricate variants, lower a floor, or downgrade a priority tier.
- Run `anki_leech_audit.py` periodically on active decks; redesign leech or high-friction cards (`buried`, `Again >= 2`, or slow recall) by fixing the underlying comprehension gap first, then splitting or rewriting with concrete cues.

## Choice-card and distractor quality

Use choice only when recognition or discrimination is the objective, not as an easier substitute for recall.

- Every distractor must be plausible to a learner with a specific misconception, and belong to the same conceptual category and granularity as the answer.
- Keep options parallel in grammar, style, precision, and approximate length. Remove lexical overlap, copied source phrases, formatting, absolutes, or unusual detail that points to the answer.
- Do not use nonsense, category errors, obviously false statements, mutually redundant options, or distractors disproved by surface inspection.
- Ensure no distractor is arguably correct under a reasonable interpretation. State whether multiple selections are allowed and make the keyed set uniquely judgeable.
- Avoid "all/none of the above" unless the learning objective genuinely requires it.
- Vary and balance answer position across a set; do not introduce a predictable position or length pattern.
- In the audit, explain the misconception targeted by each distractor and why no surface cue reveals the key.

## Section workflow

### 1. Scope one section

Choose one source section with a coherent objective. State its boundaries and defer later sections. If the source is large, do not silently draft the whole source.

### 2. Build a textual inventory

Inventory the whole section, then make the following decisions **before** writing prompts. Use the existing coverage table; no extra learner form is needed.

1. **Identify the judgment.** State the condition and the one conclusion to retrieve. For corrections, name the first wrong premise and its trigger. Repair an ambiguous question or a missing definition before attributing an error to the learner. If a step is missing, request just that step without a hint and reassess the complete reasoning. A missing step alone does not establish a misconception. After help, require independent verification in a different context before counting a guided check as passed.
2. **Check what exists.** Compare candidates with each other and with available cards, including variants. Same conditions and same judgment: reuse one adequate card or propose revising it in place. Link repeat failures to it. An existing card that directly tests the required judgment and whose prompt and answer can be verified is reused as-is; a section may then add 0 new cards. If the old deck cannot be inspected, list which candidates remain unverified; never count unverified old cards as coverage, claim a match, a clean deck or verified coverage. Planning and re-review do not authorize editing or deleting notes, rewriting existing cards, or resetting review history.
3. **Choose the medium.** Keep whole models and reconstructible derivations in notes; keep long computations and complete problem traces in practice. Extract the required or demonstrably fragile judgments. For example, when a producer waits for space while holding the lock a consumer needs to free space, test the circular dependency once, not each line of code. Neither notes nor practice substitute for required cards.
4. **Account for coverage.** For each candidate, identify the existing card to reuse, the revision or new card to audit, or the reason to omit it. Each required judgment must be directly tested by a verified card or a complete proposed draft. A mention in notes, an unresolved review, or a generic topic match cannot count. Distinguish proposed coverage from what is already in the deck. Project-level coverage requirements (including 100% P0 and P1 coverage in formal decks) remain unchanged.
5. **Stop if nothing needs changing.** If verified existing cards cover every required judgment and no other candidate merits a change, show the coverage evidence and stop. Do not draft filler, request packaging approval, or touch the deck.

Before any implementation, list:

- the section's learning objectives;
- all explicit concepts, claims, terms, symbols, abbreviations, examples, contrasts, and enumerated items;
- implied prerequisites and motivations;
- claims needing source/time grounding;
- likely logical gaps or long implicit reasoning;
- proposed atomic cards and their importance;
- a top-of-draft **Coverage × 4-Tier Priority Summary Table** (showing `P0` misconception ledger clearance, `P1` 100% exam-core coverage, `P2` union coverage, `P3` optional extensions, and explicit exclusion reasons for any `must_test=false` or screened-out item).

The inventory is a coverage map, not card code. It must make omissions visible.

### 3. Draft complete cards

Write the full learner-visible content for every proposed card: card type, domain-qualified prompt or cloze, exact expected answer, concise explanation/notes when needed, sources/time markers when required, and all choice options with the key when applicable. Use the preferred/source language and a compact, mobile-scannable layout. Drafts must be complete enough that approval fixes the actual content, not merely titles or intentions.

During planning, do not expose repository field arrays, helper calls, script structure, or packaging internals unless the user asks for them or they are needed to resolve a content decision.

### 4. Audit every card with the required template

Immediately after **each** card, output:

Follow the exact output template verbatim in [references/audit-template.md](./references/audit-template.md).

Mark every principle and each sub-rule explicitly as `符合` or `不符合`, with detailed card-specific evidence. List concepts after every card. Under check 7, identify the new retrieval cue contributed by **each** variant. Mere rewording fails: remove it and recheck the section against the original thresholds.

### 5. Self-iterate to compliance

Compare the inventory with all per-card concept lists and logic chains. Detect:

- unexplained or ambiguously scoped concepts;
- inventory concepts with no justified coverage;
- missing prerequisites or motivation;
- hidden multi-fact answers, un-split enumerations, and parts that can fail independently;
- missing, important, or overly long implicit reasoning;
- unsupported or time-sensitive claims;
- duplicates among existing cards and drafts, including variants without distinct retrieval cues;
- low-value items that should remain in notes or practice;
- clozes or distractors that leak the answer.

Revise cards, add explanations, or add necessary atomic prerequisite/bridge cards. Regenerate the affected per-card audits. Repeat until compliant or report the blocking conflict under Principle 7. Never leave a known violation for the learner to discover.

### 6. Run a hostile audit

After the ordinary audit passes, review the whole section while deliberately assuming that Principles **1, 2, and 5** and concept coverage have been violated. Try to break it by asking:

- What context would disappear if this card were shuffled into another deck?
- Can two knowledgeable graders disagree about the expected answer?
- Can the learner answer one part correctly while forgetting another independently graded fact or step?
- Does the learner-visible language match the user's preference/source, and can the card be scanned quickly on mobile without dense paragraphs, needless English, verbosity, or fragmented line breaks?
- Would removing a variant lose a distinct way of retrieving the same judgment?
- Is any word, symbol, distractor, or explanatory concept used without qualification or prerequisite support?
- Does a learner need to make an unstated, important, or long inference?
- Is the motivation or downstream use missing from the chain?
- Which exact card tests each mandatory item? Could any proposed reuse, omitted item, or mention in notes have inflated coverage? Is every exclusion justified?

Report concrete attacks and corrections. If a correction changes a card, update that card and its full audit, then rerun the hostile audit. "No issues" is acceptable only after showing what was attacked.

### 7. Request explicit confirmation

After both audits pass, validate the draft as temporary input outside the repository, deck and delivery queue. Run `python3 scripts/lint_cards.py <cards.json>`. For courses with a glossary and error ledger, also run `python3 scripts/lint_coverage.py --glossary <glossary.json> --cards <cards.json> --misconceptions <misconceptions.json> --summary` using the complete applicable coverage set. Resolve every error. If required inputs or checks are unavailable, report what remains unverified and stop before seeking approval. Never invent a passing result.

Show the final section, source and draft revision. Request approval only for that version. Identify any existing cards and proposed changes separately; obtain explicit authorization for each affected operation. A new-card approval cannot authorize changes to old cards, later sections, other versions or future edits. Do not imply implementation has begun.

### 8. Implement only the approved section

After explicit approval, map approved content to the existing 9-field contract, without adding fields:

`id`, `type`, `question`, `options`, `answer`, `notes`, `extra`, `audio`, `occlusion_image`.

Use the target project’s required build entry, including a course-specific `build_deck.py` where prescribed. For projects using the public template directly, follow `anki-open-template/skills/anki-open-template/references/card-schema.md` and the `note()` / `write_deck()` patterns in `anki-open-template/scripts/generate_apkg.py`; the template does not provide a course-specific builder. Keep JSON strict. Repeat the checks in step 7 on the final inputs before packaging. Where the project runs those checks automatically, verify the results. Any error stops packaging. Validate the resulting artifact as the project specifies. Anki tags are metadata outside the nine note fields.

Keep planning metadata such as the seven-part audit, concept lists, logic chains, and importance outside the 9-field card schema unless the user explicitly wants selected learner-facing material in `notes`.

## Completion rules

- A section is not ready for approval until every card has a complete draft, detailed 1-7 audit, exhaustive concept list, logic chain, and any choice distractor audit.
- A section is not ready for implementation until both the ordinary self-audit and hostile audit pass, the lint gates pass, and the user explicitly confirms it.
- Approval covers the named section and exact draft only. Existing-card operations require their own explicit authorization; see step 7.
- Retain all mandatory coverage and necessary prerequisite or bridge cards. Resolve every conflict identified under Principle 7 before approval. Reuse verified existing cards that directly test the required judgment; a section may add 0 new cards, and unverified old cards must be reported as unchecked.
- **Stop before offering alternatives.** “Stop” or “another day” ends the interaction without a quiz or card prompt. If the user only wants the key points, give them directly. For a requested self-check when there is no time to make and review cards, separate prompts from answers. Do not write, queue, package, or count this as card coverage.
- **Keep the audit intact.** If the user still requests cards, a shorter deadline can change the agreed section size or number of cards, never the individual audits, P0/P1 coverage, or approval. Confirm any reduced scope before applying it.
- Copyable 9-field positive/anti-pattern JSON examples (P0 atomic cards with >= 3 retrieval combinations, P1 atomic cards, and split-before/after comparisons that keep the old material) are in [references/card-examples.md](./references/card-examples.md).
