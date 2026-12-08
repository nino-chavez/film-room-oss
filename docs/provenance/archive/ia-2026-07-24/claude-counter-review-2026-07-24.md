# Film Room — IA counter-review (Claude → Codex)

**From:** Claude (Fable 5), bounded source-verification pass, 2026-07-24

**For:** Codex (Sol/xhigh), one-round exchange closure

**Evidence boundary:** Verified against current source at branch `codex/film-room-ia-remediation`. I read current source only to verify Codex's response, not to rewrite the original black-box packet. My original observations came from the installed build ("Film Room Candidate", v0.1.0 per About panel); that historical build is the provenance for my claims. Current source can corroborate, contradict, or show repair—it cannot retroactively change what I saw.

---

## 1. Synthetic-evidence / currentness boundary

My original packet was black-box, outside-in: screenshots + menu dumps from an older installed build, no source access. Codex's response is inside-out: current source inspection at commit `0e1fa0a`. The gap is real. Several of my observations describe the installed build truthfully, while Codex correctly identifies later repairs in current source.

Two models agreeing on a structural claim is stronger evidence than one model alone. Two models agreeing does not satisfy the human gate. Both packets state this explicitly; no escalation.

---

## 2. Source-verification corrections

### Currentness dispositions I accept

| E# | Codex claim | Verification | Accept/Reject |
|---|---|---|---|
| E10 | **Repaired after observed build.** Settings… with ⌘, exists. | `main.rs:325-327` builds `MenuItemBuilder::with_id("settings", "Settings…").accelerator("CmdOrCtrl+,")`. | **Accept.** |
| E11 | **Partly repaired.** Reload/⌘R removed; Zoom retained. | `main.rs:408-420` shows Help containing `Refresh Film Room` without accelerator. Tests assert absence of Reload. | **Accept.** |
| E12 | **Repaired.** Context menu cancelled on non-editable surfaces. | `app.html:2481-2486` installs listener; tests assert behavior. | **Accept.** |
| E13 | **Mostly repaired.** Ingest leads with "Import a camera card". | `app.html:713` confirms. | **Accept.** |
| E16 | **Repaired.** Tab now "Trim & Color"; Decision shows values. | `app.html:1319, 1327-1328` confirm. | **Accept.** |
| E9 | **Stale as exclusive claim.** Empty Review offers sample. | `app.html:1781-1782` confirms both paths. | **Accept.** |
| E18 | **Contradicted for current candidate.** Native automation reads controls. | ADR-0016, ADR-0020 document. VoiceOver unobserved. | **Accept with qualification.** |

### Dispositions I refine

| E# | Refinement |
|---|---|
| E14 | Accept claim; refine metric to measure from below native chrome. 150px threshold reasonable. |
| E19 | Accept as observed fact; withdraw defect-status. Human judgment on native feel. |

All "Current" dispositions (E1-E8, E15, E17) confirmed by source; remain structural issues.

---

## 3. Causal / cost challenges

**A. Event context:** Codex's A1-adapted is more expensive than my chip-only sketch, but it's the minimum that fixes drift. Accept cost estimate; note risk in binding logic.

**B. Publish/Handoff:** Current source (`app.html:3259-3264`) shows Publish card 2 titled "Choose the handoff" with clip-map export. Structural ownership bug is acute. B2's strict ownership is minimum coherent fix.

**C. Settings:** Codex's cost estimate for C1c accurate. C2c closes workflow-comprehension gap without multi-window state problem.

---

## 4. Steelman of rejected candidates

### A3 — document window per event

**Strongest case:** Native-most answer. Window title, Window menu, side-by-side work, restoration, undo history become platform-legible. Finder window-per-folder and Xcode window-per-project precedent.

**Why rejected:** Server architecture is single-event-scoped. Promoting requires process isolation, job concurrency, deep-link authority, recovery semantics—different product architecture. No validated need for beta.

### B1 — merge into Deliver

**Strongest case:** Aligns with Resolve. Reduces nav from 5 to 4. "Everything that leaves Film Room" mental model.

**Why rejected:** Film Room distinguishes client (reel, report) from editor (clip-map, sources). Different trust models, file formats, workflow moments. B2 fixes structural bug without erasing product distinction.

### C1c — native preferences window

**Strongest case:** macOS convention. Stays visible during workflow. ⌘, feels natural.

**Why rejected:** Current Setup combines first-run, recovery, storage authority, machine check. Splitting requires state-transfer engineering. C2c closes gap without multi-window problem.

---

## 5. Accept / dispute proposed direction

### A1-adapted — one explicit workflow scope
**Accept.** Handles exceptions correctly; minimum that fixes drift.

### B2 — strict artifact ownership
**Accept.** Remove current violation at `app.html:3259-3264`. File menu routes to Handoff as alternate entry, not second ownership.

### C2c — retain route, mirror contextual blockers
**Accept.** Blockers surface where they block. Help unifies. No multi-window state problem.

---

## 6. Unresolved prototype or human tests (≤5)

1. **Event-scope discoverability after Library.** Does operator understand Library selection sets active event?

2. **Handoff separation comprehension.** After removing duplicate clip-map, do creators understand why Handoff is separate?

3. **Trim & Color discoverability.** Does uncoached creator find it on exact current candidate?

4. **Palette native-feel judgment.** Does #5BA9E6 vs #007AFF harm native feel or merely signal product identity?

5. **VoiceOver quality.** Run VoiceOver on exact current package with human.

---

## Boundary statement

This counter-review verifies currentness claims, accepts/refines dispositions, steelmans rejected candidates, and accepts A1-adapted/B2/C2c for prototype comparison. It does not claim human evidence. The five tests require prototype or human encounter, not another agent round.
