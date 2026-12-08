# Film Room 0.1 assisted-beta compatibility

Status: unsigned dual-platform test artifacts are available; compatibility,
support, beta readiness, and release readiness remain open
Applies to: Film Room 0.1.0 bounded test distribution. General
representative-event instructions remain Mac-only; Windows is a separate W3
validation track.

## General Mac representative-event target

- Apple-silicon Mac (`arm64`) running macOS 12 or later.
- One local macOS account and one Film Room process at a time.
- Local or mounted camera-card folders containing MP4 clips. The operator sets
  direct-child filename patterns during Setup; the default accepts top-level
  `*.MP4` and `*.mp4`. Sony-style `C*.MP4` / `C*.mp4`, Pixel-style
  `PXL_*.mp4`, and attachment-export `att.*.mp4` patterns are covered by the
  repair contract; a real non-Sony event rerun is still pending.
- Operator-selected archive and finished-work folders that remain reachable for
  the part of the workflow that uses them. A cloud-synced folder is acceptable,
  but its provider and synchronization are outside Film Room.
- A packaged analysis runtime and ffmpeg/ffprobe build that pass the in-app
  Machine check. Mechanical package evidence does not establish compatibility
  on the recipient's machine.
- The exact current macOS test DMG is built from
  `310b7be6650e4eb6bc402cf11a2e03ce0b438a5c`, SHA-256
  `be4c58a8c6e15df75ec20242ad65ceee2ecd448a7f20015732f29cd2e571402e`.
  Its exact filename is `Film-Room-0.1.0-arm64-unsigned.dmg` and its size is
  576,186,680 bytes.
  It is unsigned except for its linker-generated ad-hoc signature,
  unnotarized, unstapled, not accepted by Gatekeeper, and has no clean-install
  receipt. A manual-open or security warning is expected and remains test
  evidence.

These points describe the intended Mac test boundary, not proven broad
compatibility or an invitation-ready beta.

## Windows W3 validation track

The public-with-link Windows artifact is a test input for the native W3
checklist—the first on-Windows install and workflow run—not a supported general
beta:

- Source:
  `ff79e4b7d9f9c6fefe516ad2a30fe79e8c6c1fca`
- Installer SHA-256:
  `82bf84f2015903b6abb8723086e0e6ea0a2d8bf903161aaf1eaf53f9c9999280`
- Exact filename and size:
  `Film-Room-0.1.0-x64-unsigned-setup.exe`, 243,150,747 bytes
- Evidence: W2 structural verification only, meaning its package structure was
  checked without executing Windows code. The installer and its packaged code
  have never run on Windows.
- Trust: unsigned; SmartScreen and install behavior remain unobserved.
- Required work: follow
  [the W3 checklist](windows-build.md#on-windows-verification-w3-walk-prerequisite)
  and record native install, runtime imports, ffmpeg capability, smoke render,
  analyze-time performance, application workflow, recovery, and uninstall
  evidence before making a Windows compatibility or support claim.

The Mac and Windows artifacts have separate source revisions. Their transport
does not close the same-revision cross-platform gate.

## Deliberately unsupported in 0.1

- Intel Macs, Linux, iPhone/iPad, and Mac App Store distribution.
- General Windows beta use. Only the exact x64 artifact above is authorized for
  bounded W3 validation; it is not a compatibility or support claim.
- Live camera capture, a shared multi-user library, network collaboration, or a
  hosted footage library.
- Automatic uploads, social posting, gallery publishing, or deletion of source
  footage as part of ordinary Review or Deliver.
- Camera formats or codecs not proven by the beta receipt. MP4 is the intended
  first test container; do not infer universal ffmpeg support.
- Running multiple analysis jobs concurrently. Film Room serializes analysis and
  exposes queued/running state in Activity.

## Capacity and storage expectations

Analysis time and storage depend on clip count, duration, resolution, codec, and
the Mac. Film Room creates app-owned proxies, thumbnails, analysis data, logs,
and renders in addition to files written to the selected finished-work folder.
The 0.1 beta does not yet publish a safe universal time or free-space formula;
the release owner must attach measured values from the exact package and the
design partner's representative event before invitation.

## Mac compatibility receipt required before a general beta invitation

Record Mac model, macOS version, camera/container/codec, clip count, source size,
free space before/after, analysis wall time, output size, Machine-check result,
and every warning or recovery in `cold-install-receipt.md`. Claims on a briefing
or download page must cite that dated receipt.

Historical only: the signed/notarized `7cfcd7b` candidate and earlier DMGs
predate Decision 0031 and must not be shared as evidence for the current app or
for non-Sony filename support. The later historical unsigned repair at
`0e1fa0a` is also not the current artifact. Neither record supplies current
signing, compatibility, or human evidence.

Decision
[0055](../../decisions/0055-unsigned-cross-platform-beta-test-distribution.md)
authorizes public-with-link transport of the two exact unsigned test artifacts.
Transport availability is not support, compatibility, beta readiness, or
release readiness.
