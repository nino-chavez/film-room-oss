# Film Room Vision first native shadow probe

Evidence type: synthetic, local, read-only shadow observation

Product base: `592ddc41c36c7792412d5ea33fbbddebee2c0584`

Date: 2026-07-25

## Question

Can Apple Vision replace the person and post-play pose observations that Film
Room currently receives from Ultralytics?

This probe does not test a volleyball detector. It cannot establish replacement
parity, human judgment, or product readiness.

## Method

The prototype compiled a small Objective-C command-line adapter against the
system Vision framework. It emitted Film Room's detector-neutral JSON contract
from 36 still frames:

- six clips from `bell-pepper-2026`;
- six clips from `jpo`;
- six clips from `event-03`; and
- one apex and one post-play frame per selected clip.

Clip selection was deterministic across each event's sorted feature records.
Frame times came from the existing historical feature document. The old
event-level `mean_persons_per_frame` value was included only as a directional
comparator; it is not a frame-specific label and was not used as training data.
Temporary frames and full JSON output stayed in `/private/tmp`.

## Result

| Measure | Result |
| --- | ---: |
| Native requests completed | 36 / 36 |
| Frames with at least one person rectangle | 29 / 36 |
| Frames with at least one body pose | 33 / 36 |
| Mean person rectangles per frame | 1.750 |
| Mean body poses per frame | 3.361 |
| Smallest returned person rectangle | 201.6 px tall |
| Selected clips' historical mean-person comparator | 4.169 |
| Volleyball provider | unimplemented |
| Cutover eligible | no |

Outdoor apex frames with distant subjects were the clearest rectangle failure.
Indoor pose observations often covered substantially more people than the
human-rectangle request. Pose presence alone does not prove raised-wrist
agreement; it requires a human-annotated test.

## Product consequence

Apple Vision's general human-rectangle request is disconfirmed as Film Room's
production person provider. It preferentially returns larger foreground
people and does not cover the small, crowded court subjects needed for subject
size, isolation, group convergence, and action tags.

The clean replacement therefore becomes:

- a Film Room-owned two-class `person` + `volleyball` detector;
- an Apple body-pose adapter retained only if a human-annotated comparison
  passes; and
- the stable observation schema between those providers and existing product
  logic.

Ultralytics remains in the branch solely as the working production engine and
historical comparator until the owned model passes the accepted gates.
