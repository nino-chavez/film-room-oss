# Desktop Activity prototype

This directory contains the bounded Desktop Activity working candidate. It is
separate from production `pipeline/app.html`.

## Run

From the repository root:

```sh
python3 -m http.server 8807 --bind 127.0.0.1
```

Open:

```text
http://127.0.0.1:8807/prototype/desktop-activity/
```

State shortcuts:

- `?state=mixed`
- `?state=running`
- `?state=queued`
- `?state=attention`
- `?state=idle`
- `?state=empty`

The footer selector exposes the same synthetic states. Cancel and retry mutate
only the in-memory prototype records and reset on reload.

## Verify

```sh
node --check prototype/desktop-activity/app.js
npx playwright test --config prototype/desktop-activity/playwright.config.mjs
```

The prototype is synthetic design evidence. It does not run a supervised
worker, change production Activity, establish native behavior, or constitute
operator approval.
