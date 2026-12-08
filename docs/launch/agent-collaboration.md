# Film Room agent collaboration

Status: official Claude Code → Codex plugin installed and verified on the
maintainer workstation; repository-specific authority and evidence rules apply

## Operating model

The integration has two layers:

1. OpenAI's official `codex@openai-codex` Claude Code plugin owns invocation,
   background jobs, status/result retrieval, cancellation, and session transfer.
2. Film Room owns product scope, branch/worktree isolation, evidence labels,
   human gates, and promotion decisions.

Do not add a second repository dispatcher around the plugin. It would duplicate
the app-server runtime while creating another place for model names,
authentication assumptions, timeouts, and failure semantics to drift.

| Need | Claude Code command | Writes product files? |
| --- | --- | --- |
| Review current work | `/codex:review --background` | No |
| Review a branch | `/codex:review --background --base <ref>` | No |
| Challenge a direction | `/codex:adversarial-review --background --base <ref> <focus>` | No |
| Investigate without edits | `/codex:rescue --background --fresh <read-only request>` | No, when the request explicitly says read-only |
| Implement an authorized fix | `/codex:rescue --background --fresh <task>` | Yes; use an isolated owned worktree |
| Continue the prior delegated task | `/codex:rescue --background --resume <follow-up>` | Depends on the original task |
| Move a Claude session to Codex | `/codex:transfer` | Creates a resumable Codex thread |

Use `/codex:status`, `/codex:result`, and `/codex:cancel` to manage background
work. Leave the automatic stop-review gate disabled by default; invoke reviews
at deliberate checkpoints instead of creating an unattended Claude/Codex loop.

## Installation and readiness

In Claude Code:

```text
/plugin marketplace add openai/codex-plugin-cc
/plugin install codex@openai-codex
/reload-plugins
/codex:setup
```

The plugin uses the global `codex` binary and the same local Codex
authentication/configuration as Codex CLI and the Codex app. Do not copy an API
key into this repository or add a new 1Password lookup for the plugin.

On 2026-07-24 the maintainer workstation was verified with:

- Claude Code `2.1.218`;
- `codex@openai-codex` `1.0.6`, enabled at user scope;
- global Codex CLI `0.145.0`;
- existing ChatGPT authentication reported ready by `/codex:setup`; and
- a read-only background task that completed in five seconds with the expected
  `OFFICIAL_CODEX_PLUGIN_OK` result and no repository changes.

## Ownership and mutation boundary

Read-only review may target an active branch. Write-capable delegation must not:

- share a dirty checkout with another active agent;
- edit another agent's branch or worktree;
- commit, push, merge, or open a PR unless the task explicitly authorizes it;
- broaden the requested product scope; or
- convert an agent result into a human observation or approval.

For write-capable work, create an isolated in-repository worktree and name one
owner. The coordinating session reviews the exact diff and verification before
promotion.

## Evidence boundary

Plugin job state and transcripts are local operational data, not Film Room
product evidence. Preserve an agent finding in Git only when it materially
informs the product:

1. redact credentials, personal data, machine-specific paths, and unrelated
   transcript content;
2. identify the agent/model only when relevant to interpreting the result;
3. label the result as synthetic or agent-generated;
4. pin the exact product revision and review scope;
5. separate observed facts from recommendations;
6. keep human UX, founder, package, and distribution gates open until the
   authorized human evidence exists; and
7. commit the result through the owning Film Room branch.

## What this does not solve

- It does not merge the hidden context of Claude Code and Codex Desktop.
- A delegated or transferred Codex thread is a distinct thread, though
  `/codex:transfer`, `/codex:status`, and `/codex:result` make it resumable and
  inspectable.
- It is not a confirmed symmetric Codex → Claude control surface. When Codex
  needs an independent Claude audit, run Claude Code separately with a
  read-only scope and hand back a redacted, exact-revision result.
- Side-by-side terminal panes remain useful for operator visibility, but they
  are a UI arrangement, not a safety or provenance mechanism.
- Neither agent may declare a real-user outcome, visual-quality judgment, or
  launch approval on the operator's behalf.
