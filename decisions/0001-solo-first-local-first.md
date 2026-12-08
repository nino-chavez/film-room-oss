# ADR-0001 — Solo-first, local-first; multi-user SaaS out of scope for the pilot

**Status:** accepted · 2026-07-16
**Context question (operator, verbatim):** "are we designing this to be a multi user saas solution or a solo solution just for me and does it even matter?"

## In plain words

**One operator, one computer, no online service**

The tool runs on the operator's own computer. Footage and event data never need an online service. Two things stay easy to move: plain files plus a small timeline database you can export, and a command-line version of the tool. We would rethink this only when the pipeline is proven AND a second paying operator exists.

## Decision

Build film-room as a **solo, local-first tool for one operator**. Multi-user SaaS is explicitly out of scope for the pilot — no auth, no tenancy, no billing, no hosted ingest in any early slice. Two cheap seams are preserved so a later SaaS pivot is a packaging change, not a rewrite:

1. **Portable event substrate (DP-4).** The event timeline (rallies, scores, actions, players, clip references) lives in files + SQLite with a documented export schema (JSON). No state that exists only inside an app process or a vendor service.
2. **Headless pipeline.** Video → events → rendered outputs is a CLI-invokable function with no UI dependency. A SaaS wraps it in a queue + object storage later; a local app wraps it in a desktop UI. Neither wrapper changes the pipeline.

## Why (the load-bearing reasons)

- **The market whitespace IS the solo/local position.** Stage 1 found nobody sells local/self-hosted, and nobody has an account model for a solo media producer who owns footage (`docs/content/research-comparables.md`, cross-cutting §1–3). Building hosted multi-tenant first would re-enter the crowded quadrant and abandon the empty one.
- **SaaS re-imports the cost structure that killed the comparables.** Hosting other people's video means per-customer storage + GPU inference — the economics that killed Athenascope and Powder (P-6). Solo-local runs at ~$0/match-hour on hardware already owned (`research/current-state/technical-feasibility.md` §5).
- **The asymmetry is one-directional.** Local→SaaS with the two seams above is packaging. SaaS→local is a rewrite (tenancy, auth, and hosted assumptions leak into everything). Choosing solo now costs near-zero optionality; choosing SaaS now costs exactly the independence the initiative exists to get (P-2, license-and-forfeit).
- **Pilot profile already answers it.** `blueprint.yml pilot_profile.monetization_side: operator` — the buyer is the operator's own production budget. There is no second user in the validated pain.

## Where it DOES matter (the three decisions this locks)

| Decision | Solo-local answer | What SaaS would have forced |
|---|---|---|
| Where state lives | Files + SQLite on operator hardware | Hosted Postgres + object storage, day one |
| Processing substrate | Apple Silicon local, cloud GPU as opt-in fallback (P-11 seam) | Per-tenant GPU queue + cost metering |
| Account model | None | Auth, tenancy, billing before any pipeline value |

Everything else — detection cascade, ranking queue, renderers, copy generation — is indifferent to the choice, which is why the answer to "does it even matter?" is: **yes, but only at these three points, and the two seams cap the cost of being wrong.**

## Consequences

- Sharing deliverables with clients (e.g., 630 Volleyball) is **distribution of rendered outputs** (a gallery link, a file drop), not multi-tenancy. If a client ever wants to run analysis themselves, that is a new initiative with a new pilot profile, not a feature.
- Revisit trigger: the pipeline proves out on real footage AND a concrete second operator asks to pay. Until both are true, any SaaS work is scope creep against this ADR.
