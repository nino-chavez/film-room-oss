#!/usr/bin/env python3
"""Club identity and brand marks (I-2) — who the work is for, and what gets
stamped on it.

  python3 club.py            # what this install will brand renders with

TWO MARKS, TWO OWNERS. The render chain composites two different PNGs and they
do not belong to the same party:

  club mark (vertical)      the CLUB's co-branded overlay — changes per club
  operator mark (horizontal) the OPERATOR's own wordmark — the same on every
                            club's work, because it says who shot it

Naming them by ROLE rather than by shape is the whole generalization a second
club needs: when one arrives, its co-brand PNG lands beside this one and the
operator's wordmark stays put. A club REGISTRY (N named clubs, per-club config,
an event-to-club column) is deliberately NOT built yet — ADR-0008 gates
second-club machinery on club #2 actually converting, and one implicit club
with a NULL club column on every row is a registry that lies. See the
prescription's I-2 item for the recorded deferral.

THE FRAGILITY THIS FIXES: brand-assets.json used to name absolute paths into
other project repositories. Those files move, get cleaned
up, and in one case were nearly lost — and every render hash-pins them into its
manifest, so a silently-swapped file corrupts the provenance record of work
already delivered. Marks now live in the app's own config directory. A path with
separators still resolves as-is, because an operator who deliberately points at
a live design-repo checkout should be allowed to.
"""
import json
import shutil
import sys
from pathlib import Path

from filmroom import CONFIG_DIR, club_name

BRAND_CONFIG = CONFIG_DIR / "brand-assets.json"
BRAND_DIR = CONFIG_DIR / "brand"

# config key -> what the mark is, in words the setup surface can show
ROLES = {"watermark_vertical": "the club's mark, for vertical clips",
         "corner_bug_horizontal": "your own wordmark, for horizontal clips"}


def resolve(value: str) -> Path:
    """A bare filename lives in the app's brand directory; anything with a
    separator (or a ~) is a path the operator chose on purpose and is honored
    as given."""
    text = str(value or "").strip()
    p = Path(text).expanduser()
    return p if (len(p.parts) > 1 or text.startswith("~")) else BRAND_DIR / text


class BrandConfigError(ValueError):
    """The config exists but can't be used. Deliberately NOT the same condition
    as 'no marks set yet': an unconfigured install is a normal early state the
    operator walks past, a corrupt one is a file someone has to repair, and the
    doctor grades them differently."""


def assets() -> dict:
    """Both marks as paths, by role key. FileNotFoundError = nothing configured
    yet; BrandConfigError = configured but broken."""
    if not BRAND_CONFIG.exists():
        raise FileNotFoundError(
            f"brand asset config missing: {BRAND_CONFIG}\n"
            f"copy {BRAND_CONFIG.with_suffix('.example.json').name} beside it, "
            f"or add your marks on the setup page")
    try:
        cfg = json.loads(BRAND_CONFIG.read_text())
        return {k: resolve(cfg[k]) for k in ROLES}
    except json.JSONDecodeError as e:
        raise BrandConfigError(
            f"brand asset config is not valid JSON ({e}): {BRAND_CONFIG}")
    except (KeyError, TypeError) as e:
        raise BrandConfigError(
            f"brand asset config needs both marks ({e}): {BRAND_CONFIG}")


def install_all(chosen: dict) -> dict:
    """Install every mark or none. Checking all the sources first keeps a bad
    second path from leaving an orphan copy of the first in the app's brand
    directory — a file nothing references, which the next reader has to guess
    about."""
    picked = {}
    for role, value in chosen.items():
        if role not in ROLES:
            raise ValueError(f"unknown brand role {role!r}")
        src = Path(str(value)).expanduser()
        if not src.is_file():
            raise FileNotFoundError(f"no such file: {src}")
        picked[role] = src
    return {role: install(src, role) for role, src in picked.items()}


def install(src: Path, role: str) -> str:
    """Copy a chosen mark into the app's brand directory and return the name to
    store. The FILENAME IS PRESERVED — every past render's manifest hash-pins
    these by name, so keeping it makes a vendored copy indistinguishable from
    the original it was copied from, and old manifests stay readable."""
    if role not in ROLES:
        raise ValueError(f"unknown brand role {role!r}")
    src = Path(str(src)).expanduser()
    if not src.is_file():
        raise FileNotFoundError(f"no such file: {src}")
    BRAND_DIR.mkdir(parents=True, exist_ok=True)
    dst = BRAND_DIR / src.name
    if src.resolve() != dst.resolve():
        shutil.copy2(src, dst)
    return dst.name


def main() -> int:
    club = club_name()
    print(f"club: {club or '— not set —'}")
    try:
        found = assets()
    except (FileNotFoundError, BrandConfigError) as e:
        print(e)
        return 1
    for key, path in found.items():
        state = "ok" if path.is_file() else "MISSING"
        print(f"{ROLES[key]:42} {state:8} {path}")
    return 0 if all(p.is_file() for p in found.values()) else 1


if __name__ == "__main__":
    sys.exit(main())
