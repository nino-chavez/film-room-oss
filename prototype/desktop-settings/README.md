# Desktop Settings prototype

This directory contains the bounded Desktop Settings working candidate. It is
separate from production `pipeline/setup.html`.

## Run

From the repository root:

```sh
python3 -m http.server 8807 --bind 127.0.0.1
```

Open:

```text
http://127.0.0.1:8807/prototype/desktop-settings/
```

State shortcuts:

- `?state=configured`
- `?state=first-run`
- `?return=ingest`
- `?return=deliver`
- `?state=machine-issue`
- `?state=save-failure`
- `?state=picker-failure`

The footer selector exposes the same synthetic states. Path selection, machine
checks, and saves mutate only in-memory prototype state and reset on reload.

## Verify

```sh
node --check prototype/desktop-settings/app.js
npx playwright test --config prototype/desktop-settings/playwright.config.mjs
```

The prototype is synthetic design evidence. It does not open a native picker,
write operator configuration, inspect machine capabilities, change production
Settings, or constitute operator approval.
