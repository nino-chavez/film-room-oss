# Apple distribution credential preflight — 2026-07-23

Result: **PASS**

## Observed machine state

- Host-level `apps/shell/scripts/sign-notarize.sh preflight` found
  `Developer ID Application: Abelino Chavez (34VZ63G58M)`.
- `xcrun notarytool history --keychain-profile filmroom-notary
  --output-format json` succeeded against Apple's service.
- The returned history contained an `Accepted` `app.zip` submission created
  2026-07-21 with request ID
  `c4c45530-5f05-4abe-b84c-df58084ada23`.
- No API key, issuer, private key, or password was read or recorded.

The first identity query ran inside a restricted process boundary and returned
zero identities. It is not the release oracle. The host-level preflight above
has access to the release keychain and supersedes that result.

## Meaning

Claude's earlier App Store Connect API registration is present and usable, and
the host release keychain has the Developer ID Application identity required to
sign Film Room.

Before every release, rerun:

```sh
scripts/release-check.sh trust
```

Build from the frozen release commit, sign nested Mach-O files and the app,
notarize/staple the app, build and verify the DMG layout, sign/notarize/staple
the DMG, and record Gatekeeper results. This receipt is machine-state evidence,
not a product-candidate notarization or distribution receipt.
