# Decision 0057 — separate incremental local feedback from Vision ground truth

Date: 2026-08-02
Status: accepted as a product and prototype direction. This decision authorizes
one synthetic click-through candidate for operator review. It does not
authorize production implementation, remote submission, private-data
transfer, training export, calibration approval, evaluation, model selection,
or product cutover.
Repository base: `ea0d565035f6259883207fd3082e403dc26e46ed`

## Context

The owned observation engine still needs calibrated human labels before real
training and model promotion. That gate does not need to stop unrelated
desktop, beta, mechanical trainer, or feedback-design work. Product use can
also make candidate corrections easier to collect, provided a casual product
gesture is never promoted into ground truth by implication.

Three interaction structures were compared against real Review cases:

| Structure | Useful case | Failure risk | Disposition |
| --- | --- | --- | --- |
| Always-inline correction controls | Fast when a person or volleyball miss is obvious during Inspect | Crowds Clip Work, interrupts every review, and makes a casual click look like a canonical label | Rejected as the default composition |
| Separate improvement inbox | Supports concentrated annotation and independent verification | Removes the frame from its editorial context and turns Vision work into a fifth everyday workflow | Retained only as the internal Vision Lab, not desktop navigation |
| Inline entry with a focused correction sheet and local queue | Keeps the current clip and frame in context while separating correction from the editorial decision | Requires explicit consequence copy and a later promotion boundary | Selected for the prototype |

The selected structure must handle five different cases without conflating
them:

1. the suggested order was unhelpful but the observations were correct;
2. a person or volleyball observation was missing or wrong;
3. pose evidence was not usable;
4. the operator noticed no problem and continued reviewing; and
5. the operator wanted to inspect or package locally saved corrections.

Current authority allows local analysis, human annotation, and model training
for the private v2 corpus. It does not allow third-party transfer, validation
evaluation, or derived-weight distribution. The product privacy contract also
promises no hidden telemetry or automatic upload.

## Decision

1. Human calibration blocks promotion of real training data and replacement
   of the production analysis engine. It does not block desktop development,
   beta testing, generated-data trainer mechanics, or a synthetic feedback
   prototype.
2. Keep two signal classes structurally separate:
   - **order feedback** records whether the suggested order or its explanation
     helped. It may inform later ordering research, but it is never a person,
     volleyball, pose, or training label;
   - **observation correction** records a candidate correction to what Film
     Room saw on one exact frame. It is not an editorial decision or rationale.
3. Add one restrained entry in Inspect, adjacent to the read-only explanation
   of why the clip was suggested. It opens a focused sheet instead of placing
   annotation controls in the everyday Clip Work stack. Review decisions,
   rationale, trim, and color remain unchanged and continue independently.
4. Bind every candidate correction to an exact source-frame hash, event-local
   source identity, frame time, observation-engine and model version,
   correction-schema version, append-only attempt identity, and the corrected
   person, volleyball, or pose observation. Never prefill a human correction
   from a historical Ultralytics output or treat an incumbent output as truth.
5. Save feedback locally by default. Show the consequence before and after
   save: nothing is uploaded, source footage is unchanged, and the record is a
   candidate that still needs review. A local package may contain only the
   selected stills, correction records, and their provenance manifest. It must
   exclude full clips, editorial decisions and rationales, unrelated media,
   validation material, and locked-test material. Creating a package does not
   authorize or perform a transfer.
6. Keep canonical promotion fail closed. A candidate correction cannot enter
   a training export until an authorized local Vision Lab imports it, an
   authorized human completes the required role-separated attempt, the
   applicable independent verification and adjudication finish, and the
   existing hash-bound campaign and exporter gates pass. The current exporter
   is not weakened by this decision.
7. Accumulate two local inputs incrementally: operator-noticed corrections and
   separately sampled check frames. Error-only corrections are biased and
   cannot stand in for representative calibration. Any calibration set must be
   frozen before independent attempts. The current 30-frame workspace remains
   the governing calibration set for the private v2 corpus unless a later
   human decision explicitly replaces it.
8. After calibration, incremental corrections may enter a candidate pool.
   Sampled double review, disagreement review, event separation, and a distinct
   validation/locked-test lane remain required. Product usage volume is not a
   quality receipt.
9. Do not add automatic upload, background sync, analytics, a public feedback
   endpoint, or a remote reviewer route. A later decision must name consent,
   source rights, retention, deletion, encryption, recipient, authorization,
   and transfer consequences before any remote submission exists.
10. Test the structure with generated names, frames, observations, hashes, and
    package contents only. The exact click-through must receive an operator
    disposition before a production contract or implementation begins.

## Meaning of a prototype pass

A pass can show that the candidate keeps editorial feedback and Vision
corrections legibly separate, explains local-only consequences, preserves the
source, exposes recovery from a local save failure, and lets the operator
inspect a bounded local package before creating it.

A pass does not prove that an operator understands or prefers the design, that
any private frame was corrected, that calibration is complete, that a package
was written, that transfer is authorized, that labels are training-ready, or
that an owned model is useful.

## Remaining gates

The immediate gate for this slice is operator review of the exact synthetic
prototype. The current private v2 model lane still requires the 30-frame human
calibration encounter, blind verification, adjudication, ontology approval,
campaign completion, an actual training freeze, real training, separately
authorized evaluation, model selection, runtime conversion, packaged shadow
parity, and cutover authority.

## Rollback

Rollback removes this decision, its synthetic prototype, and the bounded
baseline and provenance references. It does not touch private footage,
annotations, `data/vision-*`, current production analysis, the approved Review
implementation, the beta site, unsigned test artifacts, or archived Vision
provenance.
