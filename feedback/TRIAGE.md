# Feedback triage and archive index

Status: current index of retained feedback. Product authority and the latest
Desktop Review disposition live in
[`../docs/product-baseline.md`](../docs/product-baseline.md).

| Entry | Evidence class | Disposition | Where it informs current work |
| --- | --- | --- | --- |
| [`2026-07-27-desktop-review-steering.md`](2026-07-27-desktop-review-steering.md) | Direct operator review of the bounded Desktop Review prototypes and production encounter | Accepted; exact Review redesign approved for production | Product baseline, Decisions 0042 and 0043, the Desktop Review implementation contract, and production provenance |
| [`2026-08-11-volleyball-operator-workflow.md`](2026-08-11-volleyball-operator-workflow.md) | Secondhand report of an experienced volleyball media operator's personal coding workflow | Retained research input; no feature or authority follows | Product boundary and future workflow research only; do not infer sports coding, player/play identification, or camera integration |
| [`archive/2026/07/17/2026-07-17-output-routing.md`](archive/2026/07/17/2026-07-17-output-routing.md) | Operator dogfood: surprise unscoped render and reject-versus-discard distinction | Accepted into the output design; historical observation retained | `docs/content/output-layer-design.md` |
| [`archive/2026/07/17/2026-07-17-tool-ux-never-designed.md`](archive/2026/07/17/2026-07-17-tool-ux-never-designed.md) | Operator steering, corroborated by repository audit | Accepted into the UX foundation; exact Review model later superseded | `docs/content/tool-ux-design.md`, then the product baseline |
| [`archive/2026/07/17/2026-07-17-adversarial-ux-audit.md`](archive/2026/07/17/2026-07-17-adversarial-ux-audit.md) | Multi-lens synthetic audit against the old `/mock` and exact data state | Historical negative evidence; individual findings were resolved, deferred, or superseded in later slices | Use only with its named source boundary |
| [`archive/2026/07/21/g1-candidates/`](archive/2026/07/21/g1-candidates/) | Captures of bounded visual candidates | Historical comparison evidence behind Decisions 0035 and 0036 | Not the current Desktop Review visual foundation |
| [`archive/2026/07/22/g2-cold-walk/`](archive/2026/07/22/g2-cold-walk/) | Cold-walk captures, including named findings and fixes | Historical first-encounter evidence | Retain for setup/empty-state regression context |
| [`archive/2026/07/24/2026-07-24-claude-code-ia-review.md`](archive/2026/07/24/2026-07-24-claude-code-ia-review.md) | Read-only agent review at the exact commit named in the file | Synthetic corroboration with no actionable finding; never a human receipt | Historical support for Decision 0033 behavior |

The 2026-07-27 Desktop Review steering is consolidated in Decisions 0042 and
0043, `docs/product-baseline.md`, the implementation contract, and
`prototype/desktop-review-direct-grid/BRIEF.md`. It is not duplicated here as
a fabricated session transcript.

## Standing triage rules

- Operator observation and explicit direction outrank agent or synthetic
  preference.
- Every agent, capture, or automated result must name the revision or bounded
  prototype it can support.
- Synthetic evidence may reject or challenge a candidate; it cannot approve
  comprehension, comfort, native feel, or release readiness.
- Superseded feedback remains historical when it explains a decision or guards
  against regression. It does not remain in the active backlog by default.
- A second workspace is allowed only when it serves optional precision work; it
  must not recreate a mandatory second editorial pass.
- New implementation must match the exact approved prototype and recorded
  implementation contract. A materially revised candidate requires a fresh
  operator-owned design gate.
