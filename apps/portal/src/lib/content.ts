/**
 * Build-time markdown excerpt loader.
 *
 * Reads canonical docs from the repo root and returns short excerpts
 * targeting specific section headings. The full file stays in place;
 * the portal just surfaces a hook into it with a "Read full" link.
 *
 * Excerpt strategy: locate the matching heading, then take prose until
 * the next heading at the same-or-shallower depth, capped at 320 chars.
 * Bullet lists are preserved up to the cap.
 */

import { readFileSync, readdirSync } from 'node:fs';
import { resolve } from 'node:path';
import { parse as parseYaml } from 'yaml';
import { repoRoot } from './repo-root';
import { portalConfig } from './portal-config';

const REPO_ROOT = repoRoot();

const MAX_EXCERPT_CHARS = 320;

export interface Excerpt {
  /** Heading text we matched. */
  heading: string;
  /** Trimmed body content (markdown). */
  body: string;
  /** Was the excerpt truncated to fit MAX_EXCERPT_CHARS? */
  truncated: boolean;
  /** Path of the source file relative to repo root. */
  source: string;
  /** GitHub-style anchor for the heading. */
  anchor: string;
}

const fileCache = new Map<string, string>();

/** Read a repo-relative file, returning null on any error (missing/unreadable). */
function readFile(relativePath: string): string | null {
  const cached = fileCache.get(relativePath);
  if (cached != null) return cached;
  try {
    const path = resolve(REPO_ROOT, relativePath);
    const content = readFileSync(path, 'utf8');
    fileCache.set(relativePath, content);
    return content;
  } catch {
    return null;
  }
}

function githubAnchor(heading: string): string {
  return heading
    .toLowerCase()
    .replace(/[^\w\s-]/g, '')
    .trim()
    .replace(/\s+/g, '-');
}

/**
 * Pull an excerpt from a markdown file by heading match.
 *
 * @param relativePath - file relative to repo root (e.g., 'STRATEGY.md')
 * @param headingMatcher - exact heading text OR a RegExp tested against headings
 * @returns excerpt or null if heading not found
 */
export function loadExcerpt(
  relativePath: string,
  headingMatcher: string | RegExp,
): Excerpt | null {
  const content = readFile(relativePath);
  if (content == null) return null;
  const lines = content.split('\n');

  let foundIdx = -1;
  let foundDepth = 0;
  let foundHeading = '';

  for (let i = 0; i < lines.length; i++) {
    const line = lines[i]!;
    const headingMatch = /^(#{1,6})\s+(.+?)\s*$/.exec(line);
    if (!headingMatch) continue;
    const depth = headingMatch[1]!.length;
    const text = headingMatch[2]!;
    const matches =
      typeof headingMatcher === 'string'
        ? text === headingMatcher
        : headingMatcher.test(text);
    if (matches) {
      foundIdx = i;
      foundDepth = depth;
      foundHeading = text;
      break;
    }
  }

  if (foundIdx === -1) return null;

  // Collect body lines until next heading at same-or-shallower depth. Skip
  // markdown table rows/separators — raw pipes read as gibberish in a prose
  // excerpt, and the full table is one click away via the source link.
  const bodyLines: string[] = [];
  for (let i = foundIdx + 1; i < lines.length; i++) {
    const line = lines[i]!;
    const nextHeading = /^(#{1,6})\s+/.exec(line);
    if (nextHeading && nextHeading[1]!.length <= foundDepth) break;
    if (/^\s*\|/.test(line) || /^\s*\|?[\s:|-]{3,}\|?\s*$/.test(line)) continue;
    bodyLines.push(line);
  }

  // Trim, then strip inline markdown so the excerpt reads as clean prose
  // (bold/code markers, leading bullets) rather than raw syntax.
  let body = bodyLines.join('\n').replace(/^\n+/, '').replace(/\n+$/, '');
  body = body
    .replace(/\*\*([^*]+)\*\*/g, '$1')
    .replace(/`([^`]+)`/g, '$1')
    .replace(/^\s*[-*]\s+/gm, '• ')
    .replace(/\n{2,}/g, '\n\n')
    .trim();
  const truncated = body.length > MAX_EXCERPT_CHARS;
  if (truncated) {
    body = body.slice(0, MAX_EXCERPT_CHARS).replace(/\s+\S*$/, '') + '…';
  }

  return {
    heading: foundHeading,
    body,
    truncated,
    source: relativePath,
    anchor: githubAnchor(foundHeading),
  };
}

/**
 * Build a "view source on the repo host" URL for a repo-relative path, using
 * the configured repoUrl. Returns null when no repoUrl is configured (Tier 0)
 * so pages can hide the link rather than render a broken anchor.
 */
export function repoLink(relativePath: string): string | null {
  const base = portalConfig().repoUrl;
  if (!base) return null;
  const clean = base.replace(/\/$/, '');
  const rel = relativePath.replace(/^\//, '');
  return `${clean}/blob/main/${rel}`;
}

// ---------- ADR catalog ----------

/** Lifecycle of a decision, read from the ADR's own `**Status:**` line. */
export type AdrStatus = 'accepted' | 'proposed' | 'superseded' | 'unknown';

export interface AdrEntry {
  number: number;
  slug: string;
  /** The ADR's H1 — engineer register, used for the /build index. */
  title: string;
  filename: string;
  /** Parsed from the `**Status:**` line; 'unknown' when absent or unrecognised. */
  status: AdrStatus;
  /** First ISO date on the `**Status:**` line, or '' when absent. */
  filed: string;
  /**
   * Reader-facing title + summary, authored in the ADR itself under an
   * "In plain words" heading. Null when the ADR has not been given one —
   * surfaced as a visible gap rather than silently dropped, because a
   * missing summary is the drift we are trying to make impossible.
   */
  plain: { title: string; summary: string } | null;
}

/**
 * Statuses recognised on the `**Status:**` line. The line's first segment
 * (before the first `·`) is matched case-insensitively; anything else is
 * 'unknown', which renders as a neutral pill rather than a false "agreed".
 */
const ADR_STATUS_WORDS: AdrStatus[] = ['accepted', 'proposed', 'superseded'];

/**
 * Read the status line into a lifecycle word + a filed date.
 *
 * `**Status:**` is not always first on its line — ADR-0002 writes
 * `**Date:** … · **Status:** accepted · **Context:** …` — so match it
 * anywhere, and end the status value at the next separator (`·`) or the
 * next bold run, whichever comes first. The date is the first ISO date
 * anywhere on that line, which keeps working whether it sits before or
 * after the status word.
 */
function parseStatusLine(body: string): { status: AdrStatus; filed: string } {
  const line = body
    .split('\n')
    .find((l) => l.includes('**Status:**'));
  if (!line) return { status: 'unknown', filed: '' };

  const after = line.slice(line.indexOf('**Status:**') + '**Status:**'.length);
  const head = (after.split(/·|\*\*/)[0] ?? '').trim().toLowerCase();
  const status = ADR_STATUS_WORDS.find((w) => head.startsWith(w)) ?? 'unknown';
  const date = /\d{4}-\d{2}-\d{2}/.exec(line);
  return { status, filed: date ? date[0] : '' };
}

/**
 * Read the "In plain words" block: a bold first line (the reader-facing
 * title) followed by prose (the summary), ending at the next heading.
 *
 *     ## In plain words
 *
 *     **We publish this record; the tool stays local**
 *
 *     The tool runs on your own computer…
 *
 * Returns null when the heading is absent or the block has no bold title,
 * so the caller can render the gap instead of inventing copy.
 */
function parsePlainWords(body: string): { title: string; summary: string } | null {
  const lines = body.split('\n');
  const start = lines.findIndex((l) => /^##\s+In plain words\s*$/i.test(l));
  if (start === -1) return null;

  const block: string[] = [];
  for (let i = start + 1; i < lines.length; i++) {
    if (/^#{1,6}\s+/.test(lines[i]!)) break;
    block.push(lines[i]!);
  }

  const titleIdx = block.findIndex((l) => /^\*\*(.+)\*\*\s*$/.test(l.trim()));
  if (titleIdx === -1) return null;
  const title = /^\*\*(.+)\*\*\s*$/.exec(block[titleIdx]!.trim())![1]!.trim();

  const summary = block
    .slice(titleIdx + 1)
    .join('\n')
    .replace(/\*\*([^*]+)\*\*/g, '$1')
    .replace(/`([^`]+)`/g, '$1')
    .replace(/\s*\n\s*/g, ' ')
    .trim();

  if (!title || !summary) return null;
  return { title, summary };
}

let _adrCatalogCache: AdrEntry[] | null = null;

/**
 * List decision records (ADRs) sorted by number descending (newest first).
 * The directory + filename pattern come from portalConfig().decisions, so a
 * consumer can keep decisions under any folder ('decisions' by default) and
 * match any naming scheme (the default tolerates an optional "ADR-" prefix).
 * Skips the NNNN-template (number 0). Returns [] when the directory is absent.
 */
export function loadAdrCatalog(): AdrEntry[] {
  if (_adrCatalogCache) return _adrCatalogCache;
  const cfg = portalConfig().decisions;
  const dir = resolve(REPO_ROOT, cfg.dir);
  let files: string[];
  try {
    files = readdirSync(dir);
  } catch {
    _adrCatalogCache = [];
    return _adrCatalogCache;
  }

  const entries: AdrEntry[] = [];
  for (const filename of files) {
    const m = cfg.pattern.exec(filename);
    if (!m) continue;
    const number = parseInt(m[1]!, 10);
    if (Number.isNaN(number) || number === 0) continue; // skip template
    const slug = m[2] ?? '';
    let title = slug.replace(/-/g, ' ');
    let status: AdrStatus = 'unknown';
    let filed = '';
    let plain: AdrEntry['plain'] = null;
    try {
      const body = readFileSync(resolve(dir, filename), 'utf8');
      const h1 = /^#\s+(.+?)\s*$/m.exec(body);
      if (h1) title = h1[1]!;
      ({ status, filed } = parseStatusLine(body));
      plain = parsePlainWords(body);
    } catch {
      // fall back to slug-derived title; status stays 'unknown' and the
      // entry renders as a gap rather than claiming a lifecycle it lacks
    }
    entries.push({ number, slug, title, filename, status, filed, plain });
  }
  entries.sort((a, b) => b.number - a.number);
  _adrCatalogCache = entries;
  return _adrCatalogCache;
}

// ---------- Unproven outputs (actor-output.yml) ----------

/**
 * One thing the initiative has built and handed over, but has not yet watched
 * anyone succeed with. Read straight out of `actor-output.yml` — an output
 * whose `assurance.human_validation` still says `pending`.
 */
export interface PendingReceipt {
  /** Manifest id of the output, e.g. `scope-decision-aid`. */
  id: string;
  /** Repo-relative artifact path, or '' when the manifest omits one. */
  artifact: string;
  /**
   * What success would look like, in the manifest's own words — the
   * `success.statement` of every outcome this output serves. Empty when the
   * output's `serves:` refs do not resolve, which is itself worth showing.
   */
  statements: string[];
  /** Actor ids that own those outcomes, e.g. `maintainer`. */
  actors: string[];
}

const MANIFEST_FILENAME = 'actor-output.yml';

let _pendingReceiptsCache: PendingReceipt[] | null = null;

/**
 * DERIVED, not transcribed — the same rule ADR-0006 imposed on /strategy.
 *
 * "What is still unproven" is a fact the manifest already holds: every output
 * carries `assurance.human_validation`, and every outcome carries the sentence
 * that would clear it. Hand-listing them here would go stale the first time a
 * receipt lands, which is exactly the drift ADR-0006 diagnosed. Clearing a
 * receipt in `actor-output.yml` removes it from this page; there is nowhere
 * left to forget to update.
 *
 * Never throws: an absent or malformed manifest yields [], and the calling
 * page renders "nothing recorded" rather than crashing the build.
 */
export function loadPendingReceipts(): PendingReceipt[] {
  if (_pendingReceiptsCache) return _pendingReceiptsCache;

  let manifest: any;
  try {
    manifest = parseYaml(readFileSync(resolve(REPO_ROOT, MANIFEST_FILENAME), 'utf8'));
  } catch {
    _pendingReceiptsCache = [];
    return _pendingReceiptsCache;
  }

  // actor.outcome -> the outcome's success statement.
  const statementByRef = new Map<string, string>();
  for (const actor of Array.isArray(manifest?.actors) ? manifest.actors : []) {
    for (const outcome of Array.isArray(actor?.outcomes) ? actor.outcomes : []) {
      const statement = outcome?.success?.statement;
      if (typeof actor?.id === 'string' && typeof outcome?.id === 'string' && typeof statement === 'string') {
        statementByRef.set(`${actor.id}.${outcome.id}`, statement);
      }
    }
  }

  const pending: PendingReceipt[] = [];
  for (const output of Array.isArray(manifest?.outputs) ? manifest.outputs : []) {
    if (output?.assurance?.human_validation !== 'pending') continue;
    const serves: string[] = Array.isArray(output?.serves)
      ? output.serves.filter((s: unknown): s is string => typeof s === 'string')
      : [];
    pending.push({
      id: typeof output?.id === 'string' ? output.id : '',
      artifact: typeof output?.artifact === 'string' ? output.artifact : '',
      statements: serves.map((ref) => statementByRef.get(ref)).filter((s): s is string => !!s),
      actors: serves
        .map((ref) => ref.split('.')[0]!)
        .filter((id, i, all) => all.indexOf(id) === i),
    });
  }

  _pendingReceiptsCache = pending;
  return _pendingReceiptsCache;
}
