# Decision 0032 — use the official Codex plugin for Claude collaboration

Status: accepted for the isolated collaboration branch based on exact parent
`7fe2b898ce6629b5e5adc22f1c3937da9bbb3d1b`

## Context

Film Room benefits from independent Claude Code and Codex review, but an
in-repository mailbox was initially implemented before the official integration
was verified. That prototype duplicated CLI selection, app-server startup,
model configuration, job state, timeouts, and response storage.

OpenAI's official `codex@openai-codex` plugin already provides the required
Claude Code → Codex mechanics: read-only review, adversarial review, delegated
tasks, background status/results/cancellation, resume, and Claude-session
transfer into a persistent Codex thread. It uses the machine's existing Codex
binary, authentication, and configuration.

The plugin does not own Film Room's authority model or evidence semantics. It
also does not turn an existing Codex Desktop task and a Claude session into one
shared transcript.

## Decision

1. Use `codex@openai-codex` as the only Claude Code → Codex invocation layer.
   Remove the custom mailbox dispatcher, schema, configuration, tests, and
   custom Claude skill from the candidate branch.
2. Use `/codex:review` for normal read-only review and
   `/codex:adversarial-review` for design/assumption challenges.
3. Use `/codex:rescue` for product changes only when the operator authorized
   the change and the Codex run owns an isolated branch/worktree. Claude and
   Codex must not edit the same dirty checkout concurrently.
4. Prefer background jobs for non-trivial work and manage them through
   `/codex:status`, `/codex:result`, and `/codex:cancel`.
5. Leave the automatic stop-review gate disabled by default. Reviews occur at
   explicit product checkpoints; no unattended agent-to-agent loop is allowed.
6. Use `/codex:transfer` when Claude's current session context should become a
   persistent, resumable Codex thread. Do not describe the transferred thread
   as this existing Codex Desktop task.
7. Leave model and effort unset unless the operator or task calls for an
   override. Runtime selection does not change evidence requirements.
8. Keep authentication, API keys, plugin cache, job logs, and raw transcripts
   outside the repository. The plugin uses existing local Codex authentication;
   no new 1Password lookup is required.
9. Promote only materially useful, redacted agent findings into tracked
   feedback, with exact product revision and synthetic/agent-evidence labels.
10. Keep human observation, founder, visual-quality, package, and distribution
    gates distinct from agent output.

## Verification

On 2026-07-24:

- Claude Code `2.1.218` reported `codex@openai-codex` `1.0.6` enabled at user
  scope;
- the global Codex CLI was upgraded from stale `0.36.0` to `0.145.0`;
- the plugin setup check reported the existing ChatGPT authentication ready;
- a read-only background task completed in five seconds, returned
  `OFFICIAL_CODEX_PLUGIN_OK`, recorded a resumable Codex thread ID, and left the
  repository unchanged; and
- the automatic review gate remained disabled.

Repository verification requires documentation checks, `git diff --check`, and
the normal Film Room tests proportionate to this documentation-only delta.

## Rollback

Revert the repository instruction and documentation commit. Plugin
installation is user-scoped and independent of Film Room product bytes. No app
runtime, package, media, database, launch claim, or Blueprint receipt depends on
this collaboration choice.
