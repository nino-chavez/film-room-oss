import * as NavBar from '@blueprint/ui/navbar';

// Cutting Board — the initiative's display name (brand label). The Blueprint
// template ships this as REPLACE_FOR_PROJECT_NAME; it is a per-consumer
// substitution point, so setting it here does not drift from canonical chrome.
// The initiative slug in blueprint.yml stays `film-room` (Decision 0067).
// Stamped from blueprint.yml `name` at stamp time; matches the token the
// Layout uses for <title> / footer so the brand reads consistently.
const PROJECT_NAME = 'Cutting Board';

// Cutting Board mark — a play triangle inside a frame (video review), drawn
// inline in the brand color. Deliberately NOT the stamper's default
// project-logo.png: that placeholder is the bc-subscriptions "S" (recurring-
// cycle arrows) that leaked into the Blueprint template, wrong for this
// initiative. Inline + self-contained so there is no stray asset to re-leak.
function FilmRoomMark() {
  return (
    <svg
      viewBox="0 0 24 24"
      className="h-5 w-5 text-brand"
      role="img"
      aria-label={PROJECT_NAME}
      fill="none"
    >
      <rect x="3" y="5" width="18" height="14" rx="2.5" stroke="currentColor" strokeWidth="2" />
      <path d="M10 8.75 15.5 12 10 15.25z" fill="currentColor" />
    </svg>
  );
}

// Reader-job nav (Blueprint decisions/05). Each entry is a page that serves a
// declared maintainer outcome in actor-output.yml — recover-context, or
// explain-initiative when walking a guest through from one link (ADR-0006
// withdrew the assumed build-evaluator these labels used to cite). Labels name
// the reader's job, not a canonical verb. Pages with no declared reader were
// deleted, not hidden (the old 7-verb spine rendered them as empty shells).
const READER_JOBS = [
  { href: '/try',      label: 'The console' },
  { href: '/operate',  label: 'Running it' },
  { href: '/strategy', label: 'Decisions' },
  { href: '/build',    label: 'Under the hood' },
] as const;

export interface PortalNavProps {
  currentPath: string;
}

/**
 * Whole nav as a React island. Renders brand + reader-job switcher; the
 * current page is highlighted from the SSR-passed currentPath. The audience
 * switcher is retired with the verb spine — one declared viewer, one order.
 */
export function PortalNav({ currentPath }: PortalNavProps) {
  return (
    <NavBar.Root>
      <NavBar.Brand href="/">
        <FilmRoomMark />
        <span>{PROJECT_NAME}</span>
      </NavBar.Brand>
      <NavBar.Switcher>
        {READER_JOBS.map((job) => (
          <NavBar.Item
            key={job.href}
            href={job.href}
            active={
              currentPath === job.href || currentPath.startsWith(`${job.href}/`)
            }
          >
            {job.label}
          </NavBar.Item>
        ))}
      </NavBar.Switcher>
    </NavBar.Root>
  );
}
