# Film Room IA prototype

This standalone, data-free prototype compares the exact-current information
structure with the 2026-07-24 Claude/Codex convergence proposal.

It is intentionally not wired to Film Room runtime, media, profiles, jobs, or
Blueprint evidence. It exists so the operator can inspect and test the
information architecture before production implementation.

## Scenarios to inspect

1. Toggle **Current structure** / **Converged proposal**.
2. Change the working event, then visit Review, Deliver, and Handoff. The
   proposed mode must keep the event synchronized.
3. Open Library, then open a clip into Review or Deliver. The event selection
   should become the active workflow scope.
4. Compare Deliver and Handoff artifact ownership.
5. From Deliver choose **Set delivery identity**, scroll Settings, and use the
   persistent return action. The event and destination should survive.
6. In Review, activate the edit summary or **Trim & Color** and confirm focus
   moves to the first trim control.
7. In Ingest, inspect the collapsed analysis explanation and use a completed
   run's **Open Review** action.

## Review questions

- Is **Deliver** the right stage name?
- Does the working-event control read as shared scope?
- Is Library's **All events** exception clear?
- Does Handoff now explain why it is separate?
- Does the app still retain Film Room's selected Cutting Room identity?

No prototype interaction writes data.
