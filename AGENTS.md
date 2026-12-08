# Film Room agent instructions

## Product authority

Before product, design, prototype, or implementation work, read
`docs/product-baseline.md`. It records the current product intent, Desktop
Review disposition, authority order, and design gate.

When artifacts conflict, do not treat a newer prototype, agent review,
Blueprint stage cursor, or generated summary as operator approval. Use the
authority order in the product baseline and the retention classifications in
`docs/provenance/README.md`.

## Claude Code and Codex collaboration

Claude Code should use OpenAI's official `codex@openai-codex` plugin when it
needs a Codex review, challenge review, delegated task, or resumable handoff.
Read `docs/launch/agent-collaboration.md` before using a write-capable rescue.

Rules:

- Use `/codex:review` for normal read-only review and
  `/codex:adversarial-review` to challenge an approach or decision.
- Prefer background execution for non-trivial work, then use `/codex:status`,
  `/codex:result`, or `/codex:cancel`. Do not create an unattended review loop.
- Use `/codex:rescue` for edits only when the operator has authorized the
  product change and the delegated run owns an isolated branch/worktree. Never
  let Claude and Codex edit the same dirty checkout concurrently.
- Use `/codex:transfer` when a Claude session should become a persistent,
  resumable Codex thread. A transferred or delegated thread is not this current
  Codex Desktop task and does not inherit unrelated hidden context.
- Leave model and effort unset unless the task or operator calls for a specific
  override. Model choice is not a substitute for evidence or verification.
- Do not store API keys, login material, plugin cache, or raw private
  transcripts in the repository. The plugin uses the machine's existing Codex
  authentication and configuration.
- Treat every agent result as review or implementation input, not as a human
  observation, approval, or readiness receipt.
- Promote a result into tracked feedback only after redaction, an exact product
  revision, a clear synthetic/agent-evidence label, and review by the owning
  product session.

The product owner or primary agent retains integration and final judgment.
Independent agents may audit; they may not redefine scope, mutate another
agent's branch, or declare readiness.
