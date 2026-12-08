# Third-party components and licensing

Film Room is licensed under the **GNU Affero General Public License, version 3**
(`AGPL-3.0-only`). The full text is in [LICENSE](LICENSE).

## Why AGPL

This is not a preference. Film Room packages Ultralytics code and YOLO model
weights, and [Ultralytics' license terms](https://www.ultralytics.com/license)
require either an Enterprise License or publication of the entire project under
AGPL-3.0. No Enterprise License covers this project, so the whole work is
released under AGPL-3.0.

Distributing a binary that contains those components triggers the same
obligation. A binary-only release would not have avoided it.

Recorded in [Decision 0065](decisions/0065-no-buyer-posture-and-agpl-publication-path.md).

## Bundled components

| Component | Version | License | Notes |
|---|---|---|---|
| [Ultralytics](https://github.com/ultralytics/ultralytics) | 8.4.102 | AGPL-3.0 | The reason this project is AGPL. Supplies detection and pose inference. |
| YOLO weights — `yolo11n.pt`, `yolo11n-pose.pt` | — | AGPL-3.0 | Distributed by Ultralytics under the same terms as its code. |
| [PyTorch](https://pytorch.org/) | 2.7.1 / 2.13.0 | BSD-3-Clause | Inference runtime. |
| [FFmpeg](https://ffmpeg.org/) | 8.0.1 | GPL (as built) | Invoked as separate command-line executables, built with GPL components including x264 and vid.stab. |

Film Room does not rename, wrap, or conceal the FFmpeg executables. The exact
compressed source inputs, license texts, build recipe, hash manifest, and
unsigned-binary receipt ship inside the installed application at
`Film Room.app/Contents/Resources/legal/dist/ffmpeg-source`.

## Corresponding source

AGPL-3.0 requires that recipients of a binary can obtain the complete
corresponding source for that binary. This repository is that source. Any
published build must be traceable to the commit it was produced from — the
release receipts under `docs/provenance/receipts/` record the exact revision,
byte count, and SHA-256 of each candidate.

## Known gap

The in-application third-party panel (`pipeline/release-info.html`) currently
names FFmpeg only. **It does not yet name Ultralytics or the YOLO weights.**
That panel is covered by a visual baseline, so amending it is a deliberate
change with a capture step attached rather than a text edit, and it is
outstanding. This file is accurate; the in-app panel is incomplete until that
lands.

## The engine cutover does not change this document's status

Decision 0050 keeps a Film Room-owned observation engine as the accepted
direction. If Ultralytics code and weights are removed from the package, the
AGPL obligation that forced this license no longer applies to future builds —
but it continues to apply to every build already distributed under it, and this
file must then be revised rather than deleted.
