# Desktop Help prototype

This directory contains the bounded Desktop Help and Data & recovery working
candidate. It is separate from production `pipeline/help.html`.

## Run

From the repository root:

```sh
python3 -m http.server 8807 --bind 127.0.0.1
```

Open:

```text
http://127.0.0.1:8807/prototype/desktop-help/
```

State shortcuts:

- `?state=home`
- `?from=review`
- `?state=no-results`
- `?state=backup-failure`
- `?state=restore-invalid`
- `?state=active-jobs`
- `?state=restore-success`
- `?state=exit-failure`
- `?state=exit-success`

The footer selector exposes the same synthetic states. Search, downloads,
restore, exit, dialogs, and navigation mutate only in-memory prototype state
and reset on reload.

## Verify

```sh
node --check prototype/desktop-help/app.js
npx playwright test --config prototype/desktop-help/playwright.config.mjs
```

The prototype is synthetic design evidence. It does not download an export or
backup, validate or restore an archive, write an exit package, delete local
data, contact support, change production Help, or constitute operator approval.
