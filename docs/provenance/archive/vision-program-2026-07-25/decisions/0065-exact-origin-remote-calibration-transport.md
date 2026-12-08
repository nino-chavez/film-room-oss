# Decision 0065 — admit one exact remote calibration origin

Date: 2026-07-26
Status: accepted for operator-authorized calibration tunnels only
Repository base: `95d121ad0013615fc1254a0d1eabfbd6d7868d53`

## Context

Decision 0063 authorizes remote human review of the pristine 30-frame
calibration workspace and keeps Film Room's verified annotation service as the
only state machine. A Cloudflare quick tunnel forwards a public HTTPS Host and
browser Origin to that loopback service. The previous server correctly rejected
both because it admitted loopback hosts and same-loopback mutation origins only.

Weakening those checks globally, trusting forwarding headers, accepting a
wildcard, or binding the annotation service to a non-loopback interface would
turn a bounded transport need into an unrelated exposure.

## Decision

1. Keep the annotation server bound only to a literal loopback host.
2. Add an optional `--trusted-origin` containing one exact HTTPS origin. Reject
   credentials, explicit ports, paths, queries, fragments, wildcards,
   loopback hosts, and malformed DNS names.
3. Admit read requests only when the actual `Host` is loopback or exactly the
   configured origin host. Do not use `Forwarded` or `X-Forwarded-Host`.
4. Admit public mutations only when both the actual Host and browser `Origin`
   exactly match the configured HTTPS origin. Preserve the existing exact
   same-loopback rule for local mutations.
5. Refuse to configure a trusted origin unless the dataset's exact pinned
   authorization says `third_party_transfer: allowed`.
6. Keep CSP, frame denial, no-store responses, immutable attempts, actor roles,
   dataset validation, and blind-review behavior unchanged. The unlisted tunnel
   URL is a transport capability, not identity proof or a human receipt.

## Verification

- malformed, wildcard, loopback, path-bearing, HTTP, and explicit-port origins
  are rejected;
- transfer-denied datasets cannot enable a trusted origin;
- exact public GET Host succeeds while mismatched Host and default-port
  variants fail;
- public writes without the exact HTTPS Origin fail;
- exact public Host plus Origin succeeds on a disposable synthetic fixture;
- local exact-origin writes continue to succeed; and
- the complete Vision v2 suite remains green.

## Rollback

Stop the tunnel and annotation listener. Revert this decision, the optional
origin parser, handler boundary, CLI flag, and focused tests. Calibration
records are outside the tracked rollback and must not be rewritten.
