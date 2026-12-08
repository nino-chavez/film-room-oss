#!/usr/bin/env bash
# Copy this repository's committed tree into a checkout of the public mirror
# (nino-chavez/film-room-oss) and check the result. Decision 0065.
#
#   scripts/oss-sync.sh export <mirror-checkout>   copy HEAD over the mirror, then check
#   scripts/oss-sync.sh check  <dir>               check a tree only
#
# The copy is plain: redactions live in this repo's own text. Paths listed in
# scripts/oss-sync/private-only.txt are never copied; paths in mirror-owned.txt
# keep the mirror's own version. check fails when one of
# them exists in the tree, when a line matches scripts/oss-sync/forbidden.txt,
# or when gitleaks finds a secret. Screenshots are not text: a new capture that
# shows real people or a real path still needs a human look before it ships.
# The script never commits or pushes the mirror.
set -euo pipefail

ROOT="$(git -C "$(dirname "$0")/.." rev-parse --show-toplevel)"
CONF="$ROOT/scripts/oss-sync"

die() { echo "oss-sync: $*" >&2; exit 2; }

check() {
  local dir="$1" bad=0 pat rel hits
  [ -d "$dir" ] || die "no such directory: $dir"
  hits="$(mktemp)"
  while IFS= read -r pat; do
    case "$pat" in ''|'#'*) continue;; esac
    rel="${pat#/}"; rel="${rel%/}"
    while IFS= read -r hit; do
      [ -n "$hit" ] && { echo "private-only path present: $hit"; bad=1; }
    done < <(cd "$dir" && find . -path ./.git -prune -o -path "./${rel//\*\*/*}" -print)
  done < "$CONF/private-only.txt"
  if grep -rInEi --exclude-dir=.git -f "$CONF/forbidden.txt" "$dir" >"$hits" 2>/dev/null; then
    echo "forbidden terms found:"; cut -c1-200 "$hits"; bad=1
  fi
  rm -f "$hits"
  if ! gitleaks dir "$dir" --no-banner --redact --exit-code 1 >/dev/null 2>&1; then
    echo "gitleaks reported findings; rerun: gitleaks dir '$dir' --redact -v"; bad=1
  fi
  [ "$bad" -eq 0 ] && echo "oss-sync check: clean ($dir)"
  return "$bad"
}

export_tree() {
  local mirror="$1" stage
  [ -d "$mirror/.git" ] || die "not a git checkout: $mirror"
  [ -z "$(git -C "$ROOT" status --porcelain)" ] || die "commit or discard local changes first: the export copies HEAD"
  stage="$(mktemp -d)"
  # shellcheck disable=SC2064  # expand now: $stage is local to this function
  trap "rm -rf '$stage'" EXIT
  git -C "$ROOT" archive HEAD | tar -x -C "$stage"
  rsync -a --delete --exclude=/.git --exclude-from="$CONF/private-only.txt" \
    --exclude-from="$CONF/mirror-owned.txt" "$stage/" "$mirror/"
  echo "copied $(git -C "$ROOT" rev-parse --short HEAD) into $mirror"
  check "$mirror"
}

case "${1:-}" in
  export) [ $# -eq 2 ] || die "usage: $0 export <mirror-checkout>"; export_tree "$2" ;;
  check)  [ $# -eq 2 ] || die "usage: $0 check <dir>"; check "$2" ;;
  *) die "usage: $0 export <mirror-checkout> | check <dir>" ;;
esac
