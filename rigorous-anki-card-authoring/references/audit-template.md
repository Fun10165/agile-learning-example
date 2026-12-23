# Per-Card Audit Output Template

```text
Card <ID or planning label>
- Type:
- Priority tier (`P0-纠偏` / `P1-必考核心` / `P2-完整并集` / `P3-拓展视野`) + reason:
- Prompt/cloze/options:
- Expected answer:
- Explanation/grounding (source + time marker when required):

Checks 1-7
1. Context independence — [符合/不符合]: check every sub-rule separately: domain labels, standalone context, ambiguity, unique grading, and scope/time/version qualifiers; give a detailed card-specific reason for each.
2. Minimum information — [符合/不符合]: check every sub-rule separately: one fact/step, enumeration splitting, prompt/answer length, preferred/source language, concise natural Chinese where applicable, justified retention of technical English/code/symbols or a one-time bilingual term, mobile scanability with no needless line breaks or fragmented layout, image suitability, no true/false framing, and no multi-fact answer; give a detailed reason for each.
3. Grounding — [符合/不符合]: classify the claim and give its exact source and time marker, or explain precisely why it is a stable high-confidence formal fact.
4. Importance — [符合/不符合]: state the level and detailed reason, including whether a necessary low-priority role is preserved.
5. Connectivity — [符合/不符合]: check prerequisites, prior motivation card or motivation statement, downstream use, and every required bridge; give a detailed reason for each.
6. Cloze — [符合/不符合]: check whether cloze is the leanest unambiguous form, whether only a small answer span is hidden, and whether grammar leaks the answer.
7. Controlled redundancy — [符合/不符合]: identify the distinct retrieval route and counterpart, or why no redundancy is needed; separately confirm that Principles 1-2 remain intact.

All concepts mentioned
- Every concept appearing anywhere in the prompt, answer, options/distractors, explanation, source framing, or required reasoning—not only the main concept.
- For each concept: already explained / common prerequisite / requires explanation or bridge card. Even when treated as a common prerequisite, introduce it briefly before first use; a concept may not appear unexplained merely because the author assumes the reader once learned it.

Logic chain
- prerequisite → cue/condition → inference/relation → target answer → consequence/use

Choice-only distractor audit
- For each distractor: intended misconception, plausibility, category/granularity match, and why it has no answer-revealing surface cue.
```
