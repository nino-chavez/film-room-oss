# Feedback — after analysis and ranking, the output path is undefined

**Source:** operator, dogfooding session 2026-07-17. **Triage: accepted → design slice** (`docs/content/output-layer-design.md`).

Two dogfood moments in one day, same root:

1. Operator finished the 113-clip review, hit **render reel**, and got an 18.5-minute, 1.1GB rough cut of all 46 picks — then asked what the button had actually done. The tool's only answer to "review is done, now what?" was one unscoped render.
2. Mid-review, the operator surfaced that his reject basis was "not a highlight post" while noting the same clips are "still useful on the letspepper album site or might be useful to cut for a compilation reel" — routing intent that the reviews recorded in prose but the product does nothing with.

Operator statement (verbatim): "this feels like we now need to start thinking about designing the features, requirements and user experience for what to do with raw files once they have gone through analysis and ranking."

Why now is the right time (and not earlier): [[feedback-build-order]] — the pipeline is validated on real footage (113 reviewed clips, measured detector verdicts, a working end-to-end render). The output layer is the first place the substrate meets an audience other than the operator.
