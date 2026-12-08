/**
 * @blueprint/design-tokens — Tailwind preset
 *
 * Consume from a Tailwind config:
 *
 *   import bcsPreset from '@blueprint/design-tokens/tailwind';
 *
 *   export default {
 *     presets: [bcsPreset],
 *     content: [
 *       './src/**\/*.{js,ts,jsx,tsx,svelte}',
 *       './node_modules/@blueprint/ui/dist/**\/*.{js,mjs}',
 *     ],
 *   };
 *
 * Color values reference CSS variables defined in @blueprint/design-tokens/css.
 * Always import that stylesheet at the root of any consuming app/surface:
 *
 *   import '@blueprint/design-tokens/css';
 */

/** @type {import('tailwindcss').Config} */
export default {
  theme: {
    extend: {
      colors: {
        brand: {
          DEFAULT:    'oklch(var(--film-brand-lch) / <alpha-value>)',
          background: 'oklch(var(--film-brand-background-lch) / <alpha-value>)',
          foreground: 'oklch(var(--film-brand-foreground-lch) / <alpha-value>)',
        },
        success: {
          DEFAULT:    'oklch(var(--film-success-lch) / <alpha-value>)',
          background: 'oklch(var(--film-success-background-lch) / <alpha-value>)',
          foreground: 'oklch(var(--film-success-foreground-lch) / <alpha-value>)',
        },
        error: {
          DEFAULT:    'oklch(var(--film-error-lch) / <alpha-value>)',
          background: 'oklch(var(--film-error-background-lch) / <alpha-value>)',
          foreground: 'oklch(var(--film-error-foreground-lch) / <alpha-value>)',
        },
        warning: {
          DEFAULT:    'oklch(var(--film-warning-lch) / <alpha-value>)',
          background: 'oklch(var(--film-warning-background-lch) / <alpha-value>)',
          foreground: 'oklch(var(--film-warning-foreground-lch) / <alpha-value>)',
        },
        info: {
          DEFAULT:    'oklch(var(--film-info-lch) / <alpha-value>)',
          background: 'oklch(var(--film-info-background-lch) / <alpha-value>)',
          foreground: 'oklch(var(--film-info-foreground-lch) / <alpha-value>)',
        },
        background: 'oklch(var(--film-background-lch) / <alpha-value>)',
        foreground: 'oklch(var(--film-foreground-lch) / <alpha-value>)',
        contrast: {
          100: 'oklch(var(--film-contrast-100-lch) / <alpha-value>)',
          200: 'oklch(var(--film-contrast-200-lch) / <alpha-value>)',
          300: 'oklch(var(--film-contrast-300-lch) / <alpha-value>)',
          400: 'oklch(var(--film-contrast-400-lch) / <alpha-value>)',
          500: 'oklch(var(--film-contrast-500-lch) / <alpha-value>)',
        },
      },
      fontFamily: {
        heading: 'var(--film-font-heading)',
        body:    'var(--film-font-body)',
        mono:    'var(--film-font-mono)',
      },
      fontSize: {
        xs:   ['0.75rem',  { lineHeight: '1.125rem' }],
        sm:   ['0.875rem', { lineHeight: '1.25rem' }],
        base: ['1rem',     { lineHeight: '1.5rem' }],
        lg:   ['1.125rem', { lineHeight: '1.75rem', letterSpacing: '-0.01em' }],
        xl:   ['1.25rem',  { lineHeight: '1.75rem', letterSpacing: '-0.01em' }],
        '2xl': ['1.5rem',   { lineHeight: '2rem',    letterSpacing: '-0.015em' }],
        '3xl': ['1.875rem', { lineHeight: '2.25rem', letterSpacing: '-0.02em' }],
        '4xl': ['2.5rem',   { lineHeight: '2.75rem', letterSpacing: '-0.022em' }],
        '5xl': ['3rem',     { lineHeight: '3.25rem', letterSpacing: '-0.025em' }],
        '6xl': ['3.75rem',  { lineHeight: '4rem',    letterSpacing: '-0.028em' }],
        '7xl': ['4.5rem',   { lineHeight: '1',       letterSpacing: '-0.032em' }],
        '8xl': ['6rem',     { lineHeight: '1',       letterSpacing: '-0.035em' }],
      },
      borderRadius: {
        xs:  '0.25rem',
        sm:  '0.375rem',
        md:  '0.5rem',
        lg:  '0.75rem',
        xl:  '1rem',
        '2xl': '1.5rem',
      },
      boxShadow: {
        sm: 'var(--film-shadow-sm)',
        md: 'var(--film-shadow-md)',
        lg: 'var(--film-shadow-lg)',
        xl: 'var(--film-shadow-xl)',
      },
      transitionDuration: {
        instant:    '100ms',
        fast:       '150ms',
        normal:     '200ms',
        slow:       '300ms',
        deliberate: '500ms',
      },
      transitionTimingFunction: {
        standard: 'cubic-bezier(0.4, 0, 0.2, 1)',
        decel:    'cubic-bezier(0, 0, 0.2, 1)',
        accel:    'cubic-bezier(0.4, 0, 1, 1)',
        spring:   'cubic-bezier(0.34, 1.56, 0.64, 1)',
      },
    },
  },
};
