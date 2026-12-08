# Commercial decision — the club pays per-event and annually; per-family is out

**Status:** accepted · 2026-07-20
**Context question (operator, verbatim):** "the payer models would be both 2 and 3"

> **INTERNAL ONLY — deliberately not filed in `decisions/`.** The portal at
> `film-room-portal.pages.dev` is public and renders the full body of every ADR in
> that directory. This record names a real prospective client, analyzes their
> published fee schedule as a revenue pool, states a pricing posture and its
> weaknesses, and carries the negotiating position for a live conversation.
> Publishing it would hand the counterparty the preparation. It lives in
> `research/commercial/` — which the portal does not read — and is referenced from
> ADR-0004/0005 only by decision, never by content. File a sanitized public ADR if
> and when the commercial shape is settled and no longer negotiating-sensitive.

## Decision

Commercialize as **contractor-services-with-tooling**: the club pays a **per-event fee** for the work and a **modest annual platform fee** for continuity, while the operator keeps running the tool. **Per-family / per-athlete subscription is rejected**, despite being the only model with verified willingness-to-pay at scale.

This fires ADR-0003's second-person trigger (film-room was shown to the Club One director as a product, `research/current-state/club-one-director-interest.md`). It does **not** yet satisfy ADR-0001's revisit trigger, whose second half — a concrete party asking to pay — remains open.

## Why

- **ADR-0001 survives intact.** Club-buys-outcomes means no multi-tenancy, no auth, no per-tenant storage, no billing. Local-first stays true rather than becoming something to apologize for, and none of the CONFIG/SEAM/PLATFORM remediation in `research/current-state/portability-audit.md` becomes blocking.
- **It declines the hardest legal problem along with the revenue.** Per-family requires per-player identity — precisely what ADR-0002 refuses — and drags in the consent surface documented in `research/platform-publishing/bipa-and-minors.md`, where no US release form names a contractor and no opt-out mechanism exists.
- **The rejected model also fails on arithmetic**, independently of principle. Derived attach rate for recruiting video is ~10–15% of recruiting-age athletes (≈$2,700–8,000/yr for a 20-team club) — an attach to a club-funded product, never a primary line. The 60% scenario that would have made it attractive exceeds even the share of parents who merely *believe* their child is scholarship-worthy.
- **It is consistent with the PRD's own boundaries** — "No coach, parent, or recruiting persona — ever (non-goal)."

## The objection this decision has to carry

This is the shape with the **weakest external evidence**, and the record should say so:

- No club budget line exists for media. An IRS 990 join across 139 volleyball clubs puts advertising at 0.3% of expenses (median $1,630/yr); a media contractor is paid from "fees for services — other," so it **competes with coaches**, not with marketing.
- The market is **free-to-club**: photographers take free access, monetize parents, and hand clubs licensed files for website, social, and recruiting.
- Software has a ceiling near **$3,000/yr** (Gipper, the real incumbent, with OVR USA Volleyball as a customer), and clubs are trained to expect monetization features free — TeamSnap *pays* clubs for sponsorship placement.

The counter is that those are cold vendors selling into a club with no relationship, whereas this attaches to an existing paid engagement. That is an argument to make, not an assumption to hold — which is why **the per-event fee is the anchor** and the annual fee must be *earned* by visible value (the delivery report, `pipeline/report.py`).

## Consequences

- **No revenue share.** Club sponsorship inventory is venue-based — murals, banners, decals, livestream ads — with social media not a named benefit at any tier of the two real sponsorship pages fetched.
- **Scope honesty is required in the pitch.** Footage-derived content is ~15–20% of a club's annual content volume and close to 0% of revenue-driving content; the association's own guidance to clubs does not list game footage as a content type. "Fully automate our media" is not a supportable claim.
- **An unresolved fork remains** (`research/current-state/club-one-conversation-brief.md`): position as the tournament-recap component plugging into a club's existing Canva/Gipper workflow, or build the graphics-and-calendar layer and compete with Gipper directly. The evidence favors the former; the director's answers decide.
- Commercialization proceeds as a **new midstream initiative with its own pilot profile**, never as a mutation of this repo's `blueprint.yml`.
