# Launch initiative agent execution policy

This file is the handoff contract for Codex, Claude Code, or another coding agent
continuing the Film Room launch initiative.

## Model and effort routing

- Use the strongest reasoning model at **xhigh** for release architecture, data
  boundaries, security/trust, legal-distribution gates, migrations, destructive
  flows, cross-cutting journey decisions, and visual/interaction system adjudication.
  These errors are expensive and often
  look locally correct while breaking the launch contract.
- Use the strongest coding model at **high** for implementation that spans several
  modules, packaging, runtime integration, or tests with nontrivial failure modes.
- Use a balanced coding model at **high** for bounded UI components, test fixtures,
  state capture, visual regression fixtures, documentation artifacts, and independent
  audits with explicit acceptance criteria.
- Use medium effort only for mechanical, reversible work after the contract and
  file scope are fixed. Do not downshift merely because the task is long.

The primary agent owns integration and final judgment. Subagents may build bounded
artifacts or run independent audits; they do not redefine release scope or declare
a lifecycle gate passed. Dependent edits stay sequential. Independent audits may
run in parallel.

## Continuation and stop conditions

An accepted plan remains active across task and chat boundaries. Completing a
slice, passing a check, or reaching a useful progress-reporting point does not
return control to the operator by itself; report briefly and continue with the
next safe in-scope step.

Pause only when:

- every required plan outcome and receipt is complete;
- a material product choice would change scope, direction, architecture, or the
  release claim;
- continuing requires new authority, cost, destructive action, privacy exposure,
  or external coordination;
- an external dependency prevents further meaningful work anywhere else in the
  accepted plan; or
- the operator changes or cancels the plan.

If one path is blocked, continue independent plan work and keep that gate
fail-closed. Do not require “next” messages to cross intermediate milestones.

## Mandatory context before changes

1. Read `launch-contract.yml`, this directory’s readiness plan, and the release
   profile before editing launch behavior.
2. Before changing production UI, read `visual-system-audit-plan.md` and name the
   affected surface, state, component, journey, and finding or acceptance condition.
3. Read applicable `AGENTS.md`/skills in full.
4. Inspect dirty worktree changes and preserve unrelated operator work.
5. Name the lifecycle stage and receipt the change is meant to close.
6. Prefer the release profile and clean app-data root in tests; source-pilot success
   is not distribution evidence.

## Definition of done

A task is complete only when implementation, proportionate tests, user-facing
explanation, recovery behavior, and the named launch receipt all agree. A check
that cannot run must remain blocked in `scripts/release-check.sh`; never replace it
with prose or mark the parent journey complete.

UI work also requires the affected states to be recaptured and checked for
hierarchy, keyboard/focus behavior, contrast, supported-window layout, component
consistency, and recovery. A static component or style guide is not completion
evidence without the running encounter.

Both Codex and Claude Code should use the same files, gates, and receipts. The
orchestrator may choose models and effort levels without asking the operator each
time, but must surface any change in scope, external authority, cost, destructive
action, privacy exposure, or release claim.
