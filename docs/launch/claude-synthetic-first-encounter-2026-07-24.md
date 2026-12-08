# Claude synthetic first-encounter review

Status: accepted as heuristic UX input; not human-founder or second-operator
evidence

Review date: 2026-07-24

Reviewed branch tip:
`81bfbe5566158c44d4e16ab0b7ca84f7af54a478`

Reviewed product revision:
`d0852ef072af59dc27bcb017baadf44a210c82b8`

## Evidence boundary

The operator asked Claude Code, configured as Opus with the one-million-token
context window, to act as a first-time content creator and inspect the exact
local candidate without source or documentation. Claude used screenshots and
scripted browser interaction against a disposable sample profile.

Claude explicitly classified the result as synthetic evidence. The encounter:

- was performed by an AI adopting a novice persona;
- began with a pre-existing event rather than a genuine cold start;
- did not use the operator's footage;
- did not run Analyze, save review decisions, or render output; and
- cannot satisfy the founder or second-operator comprehension gates.

Claude also re-tested and withdrew an initial claim that Review was a dead
control after proving the failed click came from its automation.

## Concise encounter result

Claude understood Film Room as a local preparation pipeline that turns
camera-card footage into reviewed, lightly corrected, editor-ready clips. It
correctly inferred that creative decisions remain with the operator and that
Film Room is not a finishing editor.

The principal discovery failure was that a selected clip opens on **Decision**
while trim, exposure, temperature, saturation, and contrast sit behind the
generic **Adjust** tab. Claude eventually found the controls, but only after
hunting. It also found the term **event** unclear before learning that one
camera-card folder becomes one named event.

## Finding disposition

| ID | Synthetic finding | Disposition | Product response |
|---|---|---|---|
| CS-001 | Trim and correction are hidden behind generic **Adjust** while **Decision** is selected. | Corroborated by source, exact native tree, and the existing open human-discovery gate. | Rename the destination **Trim & Color**, name the correction job directly, and expose a selected-clip edit summary from Decision. |
| CS-002 | **Event** is unexplained jargon at the first real-footage entry. | Corroborated. The domain term remains valid after import, but the first action should start with the physical object the operator has. | Lead Ingest with **Import a camera card**, define an event as one named footage batch, and use **Analyze footage** for the action. |
| CS-003 | The practice sample is available only in Settings. | Contradicted for the unobserved empty state. Settings presents **Learn with one sample clip**, and empty Review presents **Learn with a sample** beside **Use my footage**. | No duplicate first-run control added. Preserve the existing two entry points and test them. |
| CS-004 | The app exposes no accessibility tree. | Contradicted. Computer Use read the exact native app's named navigation, tabs, transport, selected states, sliders, status regions, and window controls. Existing proxy receipts also cover named semantics. VoiceOver remains unobserved. | No speculative bridge change. Keep VoiceOver as a human/assistive gate. |
| CS-005 | Workflow tabs can read as ordinary top-level pages rather than stages acting on the current event. | Partially corroborated. The persistent numbered workflow is intentional, while state-specific copy and explicit **Open Review** actions already provide continuity. | Retain the workflow spine. Improve selected-clip edit affordance without promoting Library over the active event. |
| CS-006 | macOS **Settings…** with Command-comma is missing. | Corroborated. | Add the conventional app-menu command and route it to the existing Settings surface. |
| CS-007 | Reload and Zoom make the app feel web-like. | Not accepted as proposed. Native content zoom is an implemented accessibility requirement, and refresh is a documented recovery action for stale local UI. | Keep both capabilities. Do not trade tested recovery or legibility for a cosmetic convention claim. |

## Required follow-up

Automated and native checks may prove that the new labels, summary, focus
transfer, menu command, and responsive composition exist. A fresh uncoached
person must still establish whether they understand the product and discover
trim and correction without being told where to click.
