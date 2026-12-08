# @blueprint/design-tokens

Canonical design tokens for the film-room family — OKLCH color, type scale, spacing, motion. Framework-agnostic; consumed by React (`packages/ui`), Svelte (`apps/storefront-svelte`), vanilla HTML (`apps/demos`), and any future surface that joins the family.

## Why OKLCH

OKLCH is perceptually uniform on the lightness axis — moving from L=0.55 to L=0.62 looks like the same step regardless of hue. HSL doesn't have that property. The payoff is that we can derive backgrounds and foregrounds programmatically from a single brand triplet:

```css
.brand-tint {
  /* Derives a light-tinted background from the brand source — re-themes for free */
  background: oklch(from var(--film-brand-lch) 0.97 0.03 h);
}
```

Change `--film-brand-lch` once and every derived shade re-themes automatically. The same idiom is used in commercial storefront kits; we intentionally rhyme.

## Usage

### From a Tailwind app

```js
// tailwind.config.js
import bcsPreset from '@blueprint/design-tokens/tailwind';

export default {
  presets: [bcsPreset],
  content: [
    './src/**/*.{js,ts,jsx,tsx,svelte}',
    './node_modules/@blueprint/ui/dist/**/*.{js,mjs}',
  ],
};
```

```ts
// Entry file (e.g., main.tsx, app.svelte.ts, layout.astro)
import '@blueprint/design-tokens/css';
```

Then use Tailwind classes:

```tsx
<div className="bg-background text-foreground">
  <h1 className="font-heading text-4xl">Headline</h1>
  <p className="font-body text-contrast-400">Supporting copy</p>
  <button className="bg-brand text-brand-foreground rounded-md">Action</button>
</div>
```

### From a non-Tailwind surface (vanilla HTML, Svelte without Tailwind)

Import the CSS variables and use them directly:

```css
@import '@blueprint/design-tokens/css';

.headline {
  color: oklch(var(--film-foreground-lch));
  font-family: var(--film-font-heading);
  font-size: 2.5rem;
}
```

### From TypeScript (for token-typed component props)

```ts
import type { BcsColorRole, BcsFontSize } from '@blueprint/design-tokens/types';

interface BadgeProps {
  tone?: BcsColorRole;   // 'brand' | 'success' | 'error' | ...
  size?: BcsFontSize;    // 'xs' | 'sm' | 'base' | ...
}
```

## Namespace

All variables are prefixed `--film-*` so they never collide with merchant-supplied tokens on the storefront, the platform design system tokens in the admin marketplace shell, or host-platform tokens elsewhere.

## Files

| Path | Purpose |
|------|---------|
| `tokens.json` | Canonical source of truth — every value in `css/*.css` is generated from this file |
| `scripts/build-css.mjs` | Codegen: `tokens.json` → `css/variables.css` + `css/desktop.css`. Run after any `tokens.json` edit |
| `css/variables.css` | GENERATED. Portal color/type/motion/focus/shadow variables (light default, `data-theme` override) |
| `css/desktop.css` | GENERATED. The dark desktop-console scheme — see below |
| `tailwind/preset.js` | Tailwind preset extending color/font/radius/shadow/transition with token-bound utilities |
| `types/index.d.ts` | TypeScript types for token names |

## Theme switching (portal)

Two modes work out of the box:

| Trigger | What happens |
|---------|--------------|
| Default | Light mode |
| `<html data-theme="light">` or `data-theme="dark"` | Forced mode |

`prefers-color-scheme: dark` does **not** auto-flip the portal — that OS-driven behavior was removed 2026-05-20 (the lightness-inversion approach produced an undesigned dark surface). The portal's audience switcher hooks into `data-theme` to give consumers explicit control instead.

## Desktop console scheme

`pipeline/*.html` (the film-room desktop app — Ingest/Review/Publish/Handoff/Library) is a different domain from the portal: a control-density surface read for hours per event, with a verdict grammar (pick/keep/reject) the portal has no analog for. Rather than force that grammar onto `brand`/`success`/`error`/`warning`/`info`, it's a parallel `desktop` role set in `tokens.json`, same OKLCH format and codegen.

```css
@import '@blueprint/design-tokens/css/desktop';

.card { background: var(--surface); border-radius: var(--card-r); }
.label { font-size: var(--fs-title); }
```

`css/desktop.css` ships both the `--film-desktop-*-lch` triplets (inspectable source values) and flat aliases (`--bg`, `--accent`, `--pick`, ...) matching the names `pipeline/*.html` already writes throughout — no `oklch()` wrapper needed at the call site. The current shell direction is graphite with one restrained amber interaction accent, approved for a native review candidate on 2026-07-28 by `decisions/0047-desktop-shell-library-native-review-candidate.md`. Editorial verdict colors remain separate semantic roles.
