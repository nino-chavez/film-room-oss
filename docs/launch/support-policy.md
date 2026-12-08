# Cutting Board assisted-beta support policy

Status: closed beta with no support commitment. There is no support channel, no
response schedule, and no undertaking to answer at all. Testers reach the
maintainer through whatever channel the invitation arrived on, best effort,
or not at all. A designated contact and stated hours remain blocked pending
maintainer decision and are required before this leaves closed beta.

Do not read the absence of a channel as a light-touch version of one. Nobody is
on call. A tester who hits a wall at 11pm before an event has no path.

## Support model

The 0.1 release is an assisted design-partner beta, not self-service software.
Installation and the first representative event are scheduled with the release
owner. Support covers installation/trust, setup, analysis failures, missing media,
backup/restore, local-data exit, and understanding generated local artifacts.
There is no uptime SLA, hosted service, emergency monitoring, or promise of
support outside the schedule agreed in the beta invitation.

## Before requesting help

1. Open Activity and record the job number, state, stage, and operator-readable
   error. Do not rerun repeatedly if the same precondition remains.
2. Open Settings and note the Machine-check warning without exposing credentials.
3. For launch failure, locate
   `~/Library/Application Support/com.filmroom.shell/startup-error.txt`.
4. Record Cutting Board version, macOS version, Mac model, event name, and the exact
   action that failed.
5. Share a job log or backup only after inspecting it. They can include local
   paths, rationales, captions, and event details. Do not send source footage by
   default.

## Triage expectations

- A workaround must preserve source footage and operator decisions.
- A request for source media requires explicit operator choice and a stated
  deletion/retention plan; the synthetic sample is preferred for reproduction.
- Every repeated support question becomes a Help, recovery-copy, or diagnostic
  task before invitation beta.
- A support intervention during a cold-install receipt is recorded as an
  intervention; it cannot be relabeled as operator success.

## Release-blocking owner decision

Before inviting the first design partner, the maintainer must designate one real
contact channel visible in the invitation, Operator guide, startup-failure page,
known-issues sheet, and release notes, plus the days/hours in which the assisted
beta session is supported. Do not ship a placeholder link, fabricated address,
or unmonitored inbox.

### This requirement is already overdue

Recorded 2026-07-27, unresolved. The private beta kit went to four testers, and
at least one returned product feedback, so design partners have been invited.
This gate was supposed to precede that and did not. The maintainer's position is
that the current phase carries no support commitment, which is now stated
truthfully above rather than described as pending.

Two things follow, and neither is settled here. Either the four are design
partners, in which case a requirement was passed rather than met and the gate
should say so instead of waiting; or they are an earlier cohort this document
has no name for, in which case the phase before "design partner" needs defining
and its own — lower — bar. Choosing neither leaves a release gate blocking
something that already happened, which teaches everyone to route around it.

The gate stays red either way. There is no designated contact, and that is the
condition it checks.
