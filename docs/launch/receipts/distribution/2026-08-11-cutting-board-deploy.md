# Cutting Board download page deploy — 2026-08-11

Authority: [decisions/0067-adopt-cutting-board.md](../../../../decisions/0067-adopt-cutting-board.md)
phase 6, distributing publicly under
[decisions/0068-public-alpha-distribution.md](../../../../decisions/0068-public-alpha-distribution.md).

Result: **the canonical public address serves the renamed, signed, notarized
artifact.** This records transport and page state. It is not a release approval
and does not discharge phase 5.

## What is live

| Surface | Serves |
|---|---|
| `https://apps.ninochavez.co/cutting-board/` — canonical per 0068 | `585bcfd8` |
| `https://private-beta-kit.film-room-portal.pages.dev` — alias the router proxies | `585bcfd8` |
| `https://fd131193.film-room-portal.pages.dev` — exact deployment | `585bcfd8` |

Source revision `3e497cdb2a30594858f69fd2e17d51b58bcac418`. Zero references to the
superseded `8468210c` artifact remain on any of the three.

The macOS download resolves end to end:
`https://pub-d00a690361b94f6593ee777b13773ba2.r2.dev/releases/0.1.0/585bcfd8/Cutting-Board-0.1.0-arm64-signed-notarized.dmg`
— HTTP 200, `application/x-apple-diskimage`, 568,348,301 bytes, matching the
publication receipt byte for byte.

Gates run before deploy: `copy:check` PASS (7 rendered files, 0 findings),
`lint:portal` clean across 19 files, `walk:portal` 5 views populated with no dead
end, `test_private_beta_distribution_kit.py` PASS.

## The first deploy went somewhere nothing serves

Recorded because the trap is still in the repo.

`npm run deploy:portal` ends in `wrangler pages deploy … --project-name=film-room-portal`
with **no `--branch`**, so wrangler infers the branch from git. Run from `main`,
that produces a *production* deployment of the `film-room-portal` project. But
nothing public points at that project's production environment:

- `apps.ninochavez.co/*` is served by a Worker, `apps-ninochavez-router`, not by
  the Pages project directly.
- That router proxies `/cutting-board` to
  `https://private-beta-kit.film-room-portal.pages.dev`, which is the **preview**
  alias for the `private-beta-kit` branch.

So the first deploy (`fc46abe2`, production, branch `main`) was correct, complete,
and invisible. The canonical address kept serving the previous release. The prior
release's own receipt names `b052b1c3` as its exact deployment, and that
deployment is a `private-beta-kit` preview — so the branch, not production, has
always been the real target. The redeploy pinned it explicitly:

```
npx wrangler pages deploy apps/portal/dist --project-name=film-room-portal \
  --branch private-beta-kit --commit-dirty=true
```

**This would have happened again.** The deploy script's behaviour depended on
which branch the operator's checkout happened to be on, and the failure was
silent — a green deploy, a correct-looking preview URL, and a stale public page.

A cache-buster on the alias initially still returned the old hash, which looked
like the same problem and was not — it was ordinary CDN propagation and resolved
on its own. Both causes produce an identical symptom, so at the time the branch
check had to come first.

## The trap is closed

`deploy:portal` now pins `--branch private-beta-kit`, so the target no longer
depends on the operator's checkout. The branch name is the one ratified as the
distribution route by
[decisions/0055-unsigned-cross-platform-beta-test-distribution.md](../../../../decisions/0055-unsigned-cross-platform-beta-test-distribution.md)
and [decisions/0064-internal-alpha-distribution.md](../../../../decisions/0064-internal-alpha-distribution.md);
it is a ratified constant, not a convenience default.

Verified by deploying from a branch that is neither `main` nor
`private-beta-kit`. Source `02c7cd3`, checkout on `claude/priceless-agnesi-25ef13`;
Cloudflare recorded the result as deployment `6055e731`, environment `Preview`,
branch `private-beta-kit`. Under the old script that same run would have created
a preview alias named for the working branch, which nothing serves. The canonical
address and the alias both returned 200 with matching content, and the macOS
download still resolves at 568,348,301 bytes.

The upload reported `0 files (18 already uploaded)`: the portal build is
byte-identical to `fd131193`. That is expected — the portal reads
`docs/provenance/receipts/*.json`, not this file — so nothing about what the
public sees changed. The deploy's value is the proof above, not new content.

Two consequences follow.

**The diagnostic inverts.** Branch is no longer a candidate cause of a
stale-looking public page, so CDN propagation on the alias is now the first
suspect, not the second. Confirm the deployment hash on the exact-deployment URL
before chasing anything else.

**The convenient path now publishes.** Before this change, running
`deploy:portal` from `main` was invisible; now it reaches the address the router
proxies. `--commit-dirty=true` is still in the chain, and the outputs
`sync:docs` writes are gitignored — so a dirty tree means uncommitted source
goes public, not just generated files. The discipline the 2026-07-29 and
2026-08-10 receipts record — build from a clean, committed commit — is now
carried by the operator alone, because the script no longer fails to reach the
public surface when it is skipped.

## What this does not claim

- **Phase 5 is still red.** The visual evidence bundle remains unbound at 116
  artifacts and awaits the operator's verdict on the 2026-08-11 recapture. A
  downloadable artifact is not sign-off on how the product looks.
- **The Windows installer is unchanged.** The page still offers
  `Film-Room-0.1.0-x64-setup.exe`, unsigned, still named for the old product, and
  it is still labeled unsigned on the page. Producing a Cutting Board Windows
  installer needs a Windows machine.
- **No support promise and no general launch.** 0068 dropped the invite gate
  only; every statement about what the build is remains as it was.
