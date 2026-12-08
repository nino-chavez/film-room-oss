# Third-party components and licensing

Cutting Board is licensed under the **GNU Affero General Public License, version 3**
(`AGPL-3.0-only`). The full text is in [LICENSE](LICENSE).

## Why AGPL

Builds made before Decision 0070 packaged Ultralytics code and YOLO model
weights, and [Ultralytics' license terms](https://www.ultralytics.com/license)
require either an Enterprise License or publication of the entire project under
AGPL-3.0. No Enterprise License covered this project, so the whole work was
released under AGPL-3.0. Distributing a binary that contained those components
triggered the same obligation, and it continues to apply to every such build
already distributed.

Decision 0070 removed Ultralytics, the YOLO weights, and PyTorch from the
package. Ultralytics therefore no longer forces the licence of builds made
after that change. Cutting Board remains licensed under AGPL-3.0-only; any
change to that is a separate decision.

Recorded in [Decision 0065](https://github.com/nino-chavez/film-room-oss/blob/main/decisions/0065-no-buyer-posture-and-agpl-publication-path.md). The link is absolute because this file ships inside the application bundle, where no relative path reaches
the repository.

## Bundled components

| Component | Version | License | Notes |
|---|---|---|---|
| [CPython](https://www.python.org/) | 3.12.13 | PSF-2.0 | The app's local service runtime (python-build-standalone). |
| [Pillow](https://python-pillow.github.io/) | 12.3.0 | MIT-CMU | Image handling for delivery grading. |
| [PyYAML](https://pyyaml.org/) | 6.0.3 | MIT | Reads the app's policy and index files. |
| [FFmpeg](https://ffmpeg.org/) | 8.0.1 | GPL (as built) | Invoked as separate command-line executables, built with GPL components including x264 and vid.stab. |

## Previously bundled

Builds made before Decision 0070 also included these. Their terms continue to
apply to those builds.

| Component | Version | License | Notes |
|---|---|---|---|
| [Ultralytics](https://github.com/ultralytics/ultralytics) | 8.4.102 | AGPL-3.0 | The reason those builds were AGPL. Supplied detection and pose inference. |
| YOLO weights — `yolo11n.pt`, `yolo11n-pose.pt` | — | AGPL-3.0 | Distributed by Ultralytics under the same terms as its code. |
| [PyTorch](https://pytorch.org/) | 2.7.1 / 2.13.0 | BSD-3-Clause | Inference runtime. |

Cutting Board does not rename, wrap, or conceal the FFmpeg executables. The exact
compressed source inputs, license texts, build recipe, hash manifest, and
unsigned-binary receipt ship inside the installed application at
`Cutting Board.app/Contents/Resources/legal/dist/ffmpeg-source`.

## Corresponding source

AGPL-3.0 requires that recipients of a binary can obtain the complete
corresponding source for that binary. This repository is that source. Any
published build must be traceable to the commit it was produced from — the
release receipts under `docs/provenance/receipts/` record the exact revision,
byte count, and SHA-256 of each candidate.

## In-application panel

The in-application third-party panel (`pipeline/release-info.html`) names the
bundled runtime and FFmpeg, and states that earlier builds included Ultralytics.
This file carries the versions and licences.

## Revision history

This file was revised, not deleted, when Decision 0070 removed Ultralytics and
the YOLO weights, as its earlier text required: Decision 0050 had kept a
Cutting Board-owned observation engine as the direction, and Decision 0070
retired both that engine and the analysis it would have replaced.
