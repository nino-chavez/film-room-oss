# The local pre-edit lane — tools between the camera card and the NLE

**Date:** 2026-08-10. **Scope:** on-device applications that sit where Film Room
sits — after the card, before the timeline — and hand off to Premiere, Resolve,
Final Cut, or Avid. This is the nearest competitive ring to Film Room's
architecture, and until now it existed in this repository only as a table of
naming collisions in `docs/launch/naming/00-market-and-architecture-screen.md`.

**Source quality:** every product below was fetched from its own live site in
this session with `browse-tool` on 2026-08-10. Claims are the vendors' own words
and vendor marketing, not independent benchmarks. Where a prior repository
record disagrees with the live page, the correction is recorded in §5.

**Yardstick:** the same Jalapeño Open job spec used by
`2026-07-21-creator-editor-lane.md` §1 — sports-semantic review, rights and
credit verification, queue worth-judgment, non-destructive local review, and a
manual-editor handoff.

---

## 1. The incumbent

### Kyno (Lesspain Software)

**What it owns:** the shipping, paid version of this exact job. Kyno views,
logs, organizes, and transcodes footage, and integrates with Final Cut Pro,
Premiere Pro, DaVinci Resolve, and Avid Media Composer. It names camera and
drone owners, editors, cinematographers, journalists, and YouTubers as its
audience, and publishes named customer stories from Al Jazeera and documentary
crews.

**Platform and price:** macOS and Windows, **from $159**, one-time.

**Why it matters here:** Kyno is the price and capability floor for this lane.
A buyer evaluating Film Room's pre-edit surface has a mature, cross-platform,
$159 alternative that already does ingest, logging, organization, transcode, and
NLE handoff. Film Room's case cannot rest on doing those things; it rests on the
sports-action judgment Kyno has no notion of.

---

## 2. The direct architectural neighbors

### RushDeck — the closest shape, not yet shipped

"From Card to Archive. One App." macOS native Swift/SwiftUI, Apple Silicon and
Metal, explicitly no Electron, works fully offline. Covers project-folder
templating, verified byte-for-byte ingest with cascading copies and crash
resume, on-device transcription and translation in 30+ languages at a claimed
15x realtime, content tagging by topic (interviews, B-roll, people, locations),
a client review/approve loop, and LTO archive with a portable catalog that
travels on the tape.

**Price:** $199 one-time, optional $69 update pass, no auto-renewal. Optional
higher-accuracy analysis via Ollama or a bring-your-own OpenAI/Anthropic/Google
key. **Status: "Coming 2026" — not yet purchasable.**

Its own problem statement names Kyno as the tool people currently use for
metadata, alongside Hedge, Finder, and Canister.

**Overlap with Film Room:** local-only Mac, card-to-NLE, tagged selects exported
to Premiere/Resolve/FCP, one-time price, and the same "a production company
built the tool it needed" origin story already flagged in the naming screen.

**Where it does not reach the JPO spec:** its tagging axis is *speech and
subject* — who is talking, what the shot contains. Nothing in it judges a rally,
a contact, or a reaction. It has no rights, credit, or consent ledger, and no
worth-judgment beyond "organized." Its archive half (LTO, tape catalogs) is a
job Film Room does not do at all.

### Stringout — private alpha, editor-team framing

Mac, on-device. Transcribes, tags, and groups clips into bins so assistants and
editors "start with organized footage," plus cross-drive search of media on
unplugged drives. Positions explicitly against prep work: "Let Stringout handle
logging and first-pass media prep." **Status: private alpha**, no public price.

### Jumper — the funded, cross-platform incumbent-in-waiting

Mac and Windows, on-device, no uploads. Finds any visual or spoken content and
works with Premiere, Final Cut, Resolve, and Avid. Shows studio logos including
ITV Studios, Cineflix, and Bombardier. Free trial, no card.

**Price, from Jumper's own page:** base **$169 lifetime**; Pro **$49/mo, $399/yr,
or $599 lifetime**, adding facial recognition, people search, cross-device
analysis sharing, and agentic editing. Splayed's comparison table lists Jumper at
$29/mo, which matches nothing Jumper currently publishes — a reminder that a
competitor's table is marketing, not a price source.

### ClipRadar — retrieval only

"Local AI footage search for editors." Indexes every frame on the machine and
searches by what is on screen, what was said, or who is in frame. It is a search
layer, not a review or decision surface.

### Splayed — the free floor

Mac, fully on-device, **free forever**. Searches quotes, actions, objects,
sounds, locations, and ideas across video, audio, and images; previews the match
and sends exact in/out points to Premiere Pro or DaVinci Resolve. Also exposes
an MCP server so Claude, Codex, or ChatGPT can search and pick media directly.

Its own comparison table names Jumper, Kino, Adobe Media Intelligence, and
TwelveLabs as the field — which is the clearest available statement of how this
lane sees itself: **as a search problem**.

### EditAssist — the agent that drives the NLE

Natural-language editing agent that cuts rough assemblies from a brief, syncs
multi-cam, matches a grade, and drives Resolve, Premiere, After Effects, and
Final Cut. Intelligence runs offline on the machine, but signup is credit-based
(£15 free credit), so the commercial model is metered, not one-time.

This is the boundary Film Room deliberately does not cross. EditAssist makes the
cut; Film Room prepares the decision and leaves the cut to the operator.

---

## 3. Adjacent, previously miscategorized

- **CutBench** — **Windows, and requires an NVIDIA CUDA GPU.** Gaming footage in,
  ranked and rendered clips out through a 10-stage pipeline that ends in render,
  package, and generated descriptions. Free demo, "Steam soon." It automates
  past the point Film Room stops, on a platform Film Room's buyer does not use.
  A shape cousin, not a competitor for the same seat.
- **Framewell** — an **Adobe Bridge alternative for stills** (RAW, PSD, HEIF,
  TIFF, PDF), native Swift, pay-once. Ratings, color labels, EXIF, smart
  folders. Relevant as interaction-grammar reference for a rating-and-filter
  grid; not a video pre-edit competitor.
- **ClipMap** — the live site is a "coming soon" placeholder with no product
  information. No capability claim about it is currently supportable.

---

## 4. What the lane tells us

**The cluster has converged on search.** Kyno, RushDeck, Stringout, ClipRadar,
Splayed, and Jumper all answer the same question: *where is the shot I am
thinking of?* Their signal is transcript and visual-semantic content — speech,
objects, faces, locations. Splayed's own comparison table frames the entire
category as search.

**Nobody in this lane judges the play.** None of these products has a notion of
a rally, a contact, a reaction, or whether a moment is worth publishing. The
JPO run needed exactly that, plus two things no product here offers at all:

- a **rights, credit, and consent ledger** bound to each clip before it ships;
  and
- **worth-judgment separate from gate-compliance** — the 74 stale-but-compliant
  queue items recorded in the lane doc.

That is a sharper statement of Film Room's whitespace than the naming screen's
version. The gap is not "local card-to-editor tooling," which is now crowded
and priced. The gap is **domain judgment about the event, and provenance
attached to the decision.**

**Pricing is anchored, the anchor is one-time, and it lands in a $159–199 band.**
Kyno $159 shipping, Jumper $169 lifetime, RushDeck $199 announced, Framewell
pay-once, Splayed free. Only EditAssist (metered credit) and Jumper's Pro tier
($49/mo) charge recurring, and Jumper's Pro tier buys facial recognition, people
search, and agentic editing — capabilities, not access.

> **Superseded 2026-08-10 by [Decision 0065](../../decisions/0065-no-buyer-posture-and-agpl-publication-path.md).**
> Film Room has no buyer and will be given away. The pricing argument below is
> retained as the record of what the lane charges, but it no longer constrains
> anything. The relevant comparison is now Splayed's "free forever" row, not
> Kyno's price.

**This is a direct problem for the self-serve tier, and the commercial track
should answer it.** `research/commercial/2026-07-21-north-star/memo.md` §2 sets
a $59–79/mo self-serve tier aimed at media operators who compete with Flickday
Media for the same club work. Those operators are exactly the buyers this lane
already serves: at $59–79/mo, Film Room costs more in three to four months than
Kyno costs forever, and more in one year than Jumper's Pro lifetime licence.

That is not fatal, but it means the recurring price cannot be defended by the
organizing capability at all — that capability is a solved, one-time purchase in
this lane. It has to be carried entirely by the recurring job: repeat events,
delivery, and the rights/credit provenance no competitor here offers. If the
demo conversation prices the tool against Kyno rather than against the operator's
own labor, the tier is mispriced by roughly an order of magnitude per year.

**Two competitors share Film Room's origin story.** RushDeck and Stringout both
lead with "practitioners built the tool they needed." The customer-zero
provenance line preserved in the naming screen is real but no longer
distinctive; it is table stakes in this lane.

---

## 5. Corrections to prior repository records

`docs/launch/naming/00-market-and-architecture-screen.md` recorded these
products from search-era notes while screening names. Live pages disagree on
three points:

| Prior record | Live finding, 2026-08-10 |
|---|---|
| CutBench is "a shipping Steam application" that "runs entirely locally with no cloud, and publishes to TikTok and YouTube" | Free demo, **"Steam soon"** — not yet shipping there. Requires **Windows with an NVIDIA CUDA GPU**, so it does not compete for the Mac seat. Local-only and the posting workflow are confirmed. |
| Framewell is "a native Mac browser for rating, filtering, and organizing visual files" | Accurate, but it is a **stills** product — an Adobe Bridge alternative for RAW/PSD/HEIF. Not video. |
| ClipMap is "an announced media-workflow mark with a Pro Tools beta" | The site is a **coming-soon placeholder**. The Pro Tools beta claim is not supported by anything currently published. |

`00` also carried a standing note that CutBench belonged in the competitive
track rather than a naming table. That routing is now complete, along with the
rest of the cluster the naming rounds surfaced.

---

## 6. Research limits

- Every claim here is vendor self-description fetched on 2026-08-10. Nothing was
  installed, benchmarked, or price-verified at checkout.
- RushDeck and Stringout are pre-release; announced capability is not shipped
  capability, and either could arrive materially different or not at all.
- Jumper's prices were re-fetched from `getjumper.io/pricing` after Splayed's
  comparison table disagreed with them. The published tiers are authoritative
  here; Splayed's $29/mo figure is recorded only as the discrepancy.
- Kino, Adobe Media Intelligence, and TwelveLabs surfaced in Splayed's table and
  were **not** fetched. They are the obvious next leg.
- This note covers the pre-edit lane only. The assistant-editor, DIT/offload,
  photo-culling, and dailies-review rings are covered in the 2026-07-16 and
  2026-07-21 files in this directory.
