# Stage 2 design contract — 2026-07-17 archive

Status: historical Stage 2 method and `/mock` contract. Preserved verbatim in
substance; use [`../../product-baseline.md`](../../product-baseline.md) and
[`../../../prototype/DESIGN.md`](../../../prototype/DESIGN.md) for current
authority.

This is the checkable Stage 2 contract the methodology requires before prototype/implementation work. The deeper design authority for the tool surface is `docs/content/tool-ux-design.md` (session modes, object model, IA) and `docs/design-principles.md` (product principles DP-1..9); this file codifies the rules every UI slice is checked against. The click-through prototype itself is served at `/mock` (`pipeline/mock.html`, read-only against the real APIs) — the deliberation surface for the operator's iteration pass, per the method chain in `docs/content/product-requirements.md` §4.

## The five visual rules

1. **Match the existing product.** New slices use the visual idiom the running tool already has (queue cards, row-expand, keyboard hints). Anything that doesn't exist in the running tool yet is marked **PROPOSED** in the mock — no silently invented components.
2. **Operator terminology** (the customer terminology rule; the customer is the operator). Copy uses the operator's own vocabulary — the 26-term glossary at `docs/terminology.md` is the source of truth, enforced by `terminology-linter`. Rationale-mined tag names beat internal pipeline names on every surface.
3. **Positive framing** (the savings-first rule, adapted). Queue, not verdicts (DP-3): surfaces lead with what the footage gives — picks, keeps, highlights — before rejects and deranks; detector output is presented as candidates to decide, never as machine verdicts about the operator's work.
4. **One primary action per page.** Ingest = analyze the card dump. Review = decide the current clip. Publish = approve the previewed manifest. Handoff = open the artifact in the tool that needs it. Library = find. A destination stacking competing primary CTAs fails review — see the structural lint under invariants. (Jobs is no longer a destination: ADR-0004 demoted it to the ambient activity rail, so watch/cancel belongs to the rail, not to a page.)
5. **Progressive disclosure.** Summary first (cards, rows, counts), detail on demand (row expand, drawers, lazy video mount). Full-detail-by-default is what made the 113-clip pass cost hours.

## Testing baseline

| Category | What runs here | Sizing rationale |
| --- | --- | --- |
| Linting / typing | `npm run typecheck` for `apps/portal` (tsc via Astro); Python pipeline stays unlinted-in-CI (no CI — local-only repo, ADR-0001) but must run clean under `python3 -m compileall pipeline` | cheap; catches the import-typo class |
| Unit tests | only non-trivial logic — taxonomy/derank mining and segmentation scoring already re-derived mechanically in `docs/content/validation-script.md`; no unit tests on static HTML | methodology: don't unit-test UI without behavior |
| E2E `@smoke` (Playwright) | `tests/smoke.spec.mjs` — boots via `serve.sh`: the app shell renders the five pipeline-order destinations (Ingest, Review, Publish, Handoff, Library) and each activates alone | happy-path per top-level flow, deliberately narrow |
| Lighthouse | **skipped with reason**: the tool is operator-only on localhost (engineers-only design bar); revisit for `apps/portal` if the Pages deploy ever gains a non-operator audience | audience sets the bar |
| Gitleaks / secret scan | `gitleaks detect` locally before any portal deploy (no remote, no CI to host it); Dependabot n/a until a remote exists | non-negotiable before anything ships off-machine |

## Architectural invariants

1. **Boundary parsing.** JSON from `pipeline/serve.py` is parsed and validated at the fetch boundary; no UI code reaches into unparsed shapes deep in a component.
2. **Pages declare their own metadata.** Each destination declares its own identity/config (the `window.PROTO_PAGE` pattern). The mock is single-file today; on promotion to multi-page, per-page metadata comes with it — the server never hardcodes page identity.
3. **Single Providers interface.** Cross-cutting concerns — keyboard map, nav, job-progress toasts — live in one shell module shared by destinations, not copy-pasted per page.
4. **One primary CTA promoted to structural lint.** The `@smoke` suite asserts the nav exposes exactly the five pipeline-order destinations and each activates alone; when the mock's dead buttons go live in implementation, the same suite gains the one-primary-action-per-destination assertion (the CTA lint) — mechanical, not editorial.

## Confident preview

`apps/portal` is a stakeholder review surface — one confident take per route, not a deliberation venue (per `confident-preview-rule.md`). Deliberation and variant-walking happen at `/mock` and in `decisions/` ADRs; only the picked take ships in the portal.
