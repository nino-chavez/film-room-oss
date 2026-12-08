# Cold-install and activation receipt

Use this on a clean Apple-silicon Mac or macOS account with no Film Room source
checkout, Homebrew, Node, Python environment, FFmpeg install, or founder config.
The observer may take notes but must not explain the interface until the operator
has declared themselves blocked.

## Build under test

- Version / commit: Film Room 0.1.0 /
  `311b8f0b60d207b422aeb46ad858932fd7dea7aa`
- DMG SHA-256:
  `456e5efe864fcb57db1c9a9c10b30e50ee3a16d9c895269a6386e0f25a8a0389`
- macOS version and Mac model:
- Build, signing, notarization, and Gatekeeper receipts attached at:
  `receipts/distribution/2026-07-23-analysis-guidance-signed-notarized-dmg.md`
- Operator role and prior creative-tool experience:
- Observer:
- Date:

## Walk

| Checkpoint | Pass condition | Time | Wrong turns / questions / intervention |
|---|---|---:|---|
| Understand | Operator says what Film Room takes in and produces | | |
| Download | Operator identifies the authentic file and version | | |
| Install | Drag/install/launch succeeds without bypassing trust | | |
| Privacy | Operator can say what stays local and whether anything auto-uploads | | |
| Practice start | Operator finds and installs the sample without setup help | | |
| First decision | Operator plays SAMPLE-001 and chooses a decision intentionally | | |
| Follow-through | Operator predicts where output or handoff is next | | |
| Settings | Operator can return to setup and explain required vs optional fields | | |
| Real ingest | Operator selects media, names the event, and starts analysis | | |
| Recovery | Observer introduces one wrong/unavailable folder; operator recovers | | |
| Activity | Operator finds progress, failure detail, and rerun | | |
| Output | Operator locates a local result and knows it was not posted | | |
| Data | Operator identifies app data vs source footage | | |
| Help | Operator finds the guide and answers one vocabulary question | | |
| Visual hierarchy | Operator identifies the current job, primary action, status, and recovery without an explanation | | |
| Keyboard and focus | Operator completes the sample decision and reaches Help without losing visible focus | | |
| Window layout | At both audited window sizes, primary actions remain visible and no workflow-critical content is clipped | | |
| State recognition | Operator distinguishes loading, warning, failure, resume, and success without relying on color alone | | |

## Receipt verdict

- Minutes to sample decision:
- Minutes to first useful real output, excluding analysis wall time:
- Engineer interventions:
- Unrecoverable errors:
- Questions that belong in the interface:
- Questions that belong in Help:
- Visual hierarchy, component, or layout failures:
- Keyboard/focus failures:
- Design explanations supplied by observer:
- Package/environment defects:
- Verdict: PASS / BLOCKED
- Required fixes before next operator:

A pass requires zero engineer interventions, sample decision in five minutes or
less, useful real output in twenty active minutes or less, and recovery from the
introduced error. It also requires zero design explanations from the observer and
no open P0/P1 findings in the visual-system ledger. Record a blocked step honestly;
do not complete it for the operator.
