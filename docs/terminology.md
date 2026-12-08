# Terminology — film-room

Canonical vocabulary for every user-facing surface (portal, queue UI, docs/content). Enum-like vocabularies additionally live in `pipeline/taxonomy.py` (machine source, drift-checked at init); this table is the human glossary.

| Term | Definition |
|---|---|
| operator | The solo user (photographer/videographer) who makes every editorial decision and marks the moment. |
| per-play clip | A short clip the operator triggered in-camera around one play — the primary footage mode; enters the pipeline pre-segmented. |
| continuous footage | Full-match video from an uncontrolled camera. Historical research term: segmenting it into rally candidates was never shipped, and Decision 0070 retired the analysis it would have fed. |
| event timeline | The SQLite substrate (sources, clips, events, features, reviews) that all outputs render from — the durable asset (DP-4). |
| clip | A reviewable span of a source: in the current product, the whole file (per-play), opened in capture order. Historical continuous-footage research also recorded nominated windows. |
| rally candidate | Historical research term (retired by Decision 0070). A time window the segmenter nominated as probably containing live play. |
| nominator | Historical research term (retired by Decision 0070). A cheap detector that surfaced candidates for review or refinement. |
| review queue | The Review surface: clips in capture order, awaiting an operator decision. |
| pick / keep / reject | Operator decisions on reel candidates: pick and keep both retain the clip (pick also routes it to the social drip), reject archives it. See triage / curate for how the two passes name and order these. |
| triage / curate | The two-pass reel review model. Triage is the fast first pass over every clip (keep / highlight / reject); curate is the refinement pass over triage's keeps (pick / keep only). |
| highlight | Triage's button label for a pick decision — same stored value as curate's pick, distinguished because triage is a fast flag ("obvious social clip, revisit later") rather than curate's final call. |
| social drip | The recurring social-media posting cadence a curate pick feeds, as opposed to the season/album pool every keep feeds. |
| accept / trim | Historical research term (retired by Decision 0070): operator decisions on rally candidates. Trim remains the operator's nondestructive start/end adjustment. |
| rationale | The operator's one-line reason for a decision. It records editorial context; it does not train a ranker. |
| beauty arm | Historical research term (retired from the product by Decision 0070). Ranking arm for photographic craft: subject size at apex, isolation, frozen ball, clean background (DP-8). |
| story arm | Historical research term (retired by Decision 0070). Ranking arm for narrative payoff: high-value play plus visible emotion/celebration (DP-8). |
| apex | Historical research term (retired by Decision 0070). The measured peak-action instant of a clip (top-decile frame motion). Superseded on product surfaces by moment. |
| moment | The instant the operator marks in Inspect as a clip's key action (`A`, which also makes the clip a Highlight if it is not one; `M` remains mute). The reel's slow-motion window and the poster key on it. Operator-authored, append-only, latest wins; analysis never sets it. |
| post-window | Historical research term (retired by Decision 0070). The aftermath window after live play, scanned for celebration signals (pose energy, group convergence). |
| feature | A single measured signal on a clip, stored with provenance (`script@version`). |
| provenance | Which script/experiment version produced a stored number — every feature and event carries one. |
| sighting | A detector-written team/jersey observation (color, verbatim jersey text, confidence) awaiting human resolution — detectors never name teams or players. |
| proxy | A smaller, aspect-correct transcode used for playback and posters; originals stay untouched. |
| source | A physical media file on the operator's hardware; identity is content-hashed so renames dedupe. |
| DP | Design principle (docs/design-principles.md, DP-1..DP-9). |
| ADR | Architecture decision record (decisions/). |
| VLM | Vision-language model — used for describe/tag duty; measured unfit for unattended ranking here. |
| CV | Computer vision — the measured, local, deterministic feature tier; a research term since Decision 0070 removed it from the product. |
| IoU | Intersection-over-union: overlap metric between predicted and labeled rally spans. |
| SAR | Sample aspect ratio: per-pixel shape metadata; mismatched SAR was the proxy-distortion bug Exp 2e caught. |
