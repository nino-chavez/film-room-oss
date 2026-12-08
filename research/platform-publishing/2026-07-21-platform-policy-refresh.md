# Platform publishing-policy refresh — verified against live sources, 2026-07-21

Scope: check five claims about Instagram/Meta, TikTok, and YouTube Shorts publishing
policy that would bear on a tool that drafts captions but never posts (ADR-0005,
`/Users/operator/Workspace/dev/wip/film-room-wt-golden/decisions/`). Every claim below was
fetched in this session on 2026-07-21; sources fetched are marked **verified**, sources
found only via search-result snippets (not fetched) are marked **unverified — snippet
only**. Nothing in this file was answered from model memory.

## 1. Instagram five-hashtag cap

**Verified** — fetched digitaltrends.com/social-media/instagram-now-limits-you-to-five-hashtags-per-post/,
published 2025-12-19. This is press coverage (**secondary**), not a Meta announcement:
the article's own evidence is a post by Instagram chief Adam Mosseri on his personal
Instagram advice channel, quoting him: "a few specific tags actually perform better than
a long list of generic ones." The article says Instagram tested a three-hashtag limit
before rolling out five more broadly. I found no primary Meta/Instagram newsroom post
confirming a hard cap — only Mosseri's in-app statement as relayed by the press.

**What it means for film-room**: the caption drafter should default to ≤5 hashtag
suggestions per platform-targeted draft, not because a hard technical limit is proven,
but because the platform's own head of product is on record discouraging more. Doesn't
change ADR-0005 — still a draft, operator still decides what ships.

## 2. Trial Reels

**Verified** — fetched about.fb.com/news/2024/12/trial-reels-try-content-non-followers-first-see-what-perfoms-best/
(the URL given in the task, `...trial-reels-...`, 404'd; corrected URL found via search
and fetched directly). **Primary source**, Meta newsroom, dated 2024-12-10.

Trial Reels: a creator posts a reel that Instagram shows first to non-followers only.
Performance data arrives within ~24 hours; the creator then chooses whether to push it to
their full follower base with one tap. Rollout was "eligible creators" initially,
expanding globally in the following weeks. This is nearly two years old as of 2026-07-21,
not new — the task brief's framing as a 2026-current item is dated.

**What it means for film-room**: Trial Reels is a two-stage publish decision (test, then
promote-to-followers), not a draft/queue mechanism film-room would need to model. It's
Instagram's own reach-testing feature and sits entirely on their platform — nothing for a
local tool to integrate with, since ADR-0005 already stops before any posting step. No
action needed.

## 3. Meta's 2026 "AI drives performance" emphasis on original content

**Verified** — fetched about.fb.com/news/2026/01/2026-ai-drives-performance/amp/.
**Primary source**, Meta newsroom.

Quoted claims: Instagram "increased the prevalence of original content in the US by 10
percentage points in Q4," with "75% of recommendations now coming from original posts."
Nearly 10% of daily Reels views now come from content made in Meta's "Edits" app. Meta
frames 2026 as an AI-driven year: AI-generated-media daily active users "tripled
year-over-year in Q4 2025," and AI dubbing serves "hundreds of millions" of translated
video views daily.

**What it means for film-room**: this is a ranking-algorithm signal, not a publishing
rule — Meta is rewarding original (non-reposted, non-recycled) content in distribution,
not restricting what can be posted. Relevant to editorial judgment (film-room's caption
drafts and clip selection should favor original game footage over recuts of other
creators' content) but it's not a constraint the tool needs to enforce mechanically.

## 4. Instagram Best Practices education hub

**Verified** — fetched about.fb.com/news/2024/10/best-practices-education-hub-creators-instagram/.
**Primary source**, Meta newsroom, dated 2024-10 (task brief's date is correct).

It's an in-app resource (in the professional dashboard) covering five categories:
Creation (posting frequency, reel length, trending audio, hashtag use), Engagement,
Reach (algorithm/follower-growth info), Monetization, and Guidelines (Community
Guidelines links). Combines general tips with account-specific personalized data plus
creator-made educational reels. Meta said it would keep expanding the hub.

**What it means for film-room**: no policy constraint — it's a UI feature living inside
Instagram's own app, not something a third-party tool interacts with or needs to mirror.
No action.

## 5. TikTok and YouTube Shorts equivalents

**TikTok hashtag cap — unverified, weak evidence.** Search turned up multiple secondary
posts (MediaPost, Planoly, assorted TikTok "trending" pages) claiming TikTok began
warning users of a 5-hashtag cap starting mid-2025. I fetched one of these
(planoly.com/blog/tiktok-5-hashtag-limit) directly: it cites no official TikTok
statement, links no source, and its own "last updated" date (2025-11-11) reads as
fabricated/templated content, not a dated report. I checked TikTok's newsroom
(newsroom.tiktok.com/en-us) directly — the current front page has no post about hashtag
limits or posting-policy changes; the closest live item is an unrelated album-promotion
feature from 2026-07-17. **Do not treat the TikTok 5-hashtag claim as confirmed.** Given
Instagram's confirmed guidance in the same direction (item 1), a conservative 5-tag
default for TikTok drafts is reasonable as a *precaution*, not because TikTok policy is
verified.

**YouTube Shorts — verified, no hashtag or posting cap found.** Fetched
blog.youtube/inside-youtube/the-future-of-youtube-2026/, CEO Neal Mohan's 2026 letter,
published 2026-01-21. **Primary source.** No hashtag limit is stated. Relevant policy
signal: YouTube is requiring disclosure for "realistic altered or synthetic content" (AI
transparency labeling) and is running spam-reduction against "AI slop." No original-vs-
repost ranking boost is claimed the way Meta claims one, but the disclosure requirement
is a real constraint on any tool that could eventually touch AI-generated video.

**What both mean for film-room**: neither platform publishes a documented, sourced
hashtag cap as of this session. YouTube's AI-disclosure requirement is the one concrete
forward-looking constraint: if film-room's pipeline ever produces AI-altered or synthetic
video (it currently doesn't — grading/stabilization via ffmpeg is not "synthetic" in the
platform's sense), a disclosure-flag field in caption/publish metadata would become
relevant. Today, with ADR-0005 keeping the tool at draft-only and ADR-0002 barring
identity features, none of this reaches film-room's actual surface area — it's context
for the human operator manually posting drafts, not something the tool must encode.

## Net read for ADR-0005

None of the five items require a change to ADR-0005 or any other ADR. The one
actionable, well-evidenced item is #1 (Instagram's Mosseri-stated hashtag guidance) —
worth reflecting as a soft default (≤5 suggested hashtags) in whatever caption-draft
template film-room uses, sourced to Mosseri's statement, not a fabricated "TikTok also
requires this" justification. Everything else is either platform-internal (Trial Reels,
Best Practices hub) or a ranking signal for human judgment (original-content boost, AI
disclosure), not a publish-time gate — consistent with the tool never auto-posting.
