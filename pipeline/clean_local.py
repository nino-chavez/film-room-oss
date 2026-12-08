#!/usr/bin/env python3
"""Storage discipline: release local video once uploads are VERIFIED (2026-07-19).

  python3 pipeline/clean_local.py --event jpo --drive-folder media-jalapeno-2026-vids \
      [--stream-map /tmp/jpo-stream-map.json] [--execute]

Holds unless every gate passes; default is a dry-run report.
  Gate 1 (raws → Drive): every local raw referenced by the event's sources
    exists in the Drive mount folder with a matching byte size.
  Gate 2 (edits → gallery): if data/deliver/<event> exists, a stream-map JSON
    (written by ingest-video-local.ts) must carry an entry per manifest clip.
With --execute: repoints sources.path at the Drive mount (renders hydrate on
demand through File Provider), then deletes the local raw dirs and the deliver
dir. Proxies/thumbs stay — they are the working set the app plays and the
substrate rebuilds from. Known trade: absolute mount paths fail serve.py's
_media root check, which only affects rally-queue source playback (per-play
playback uses proxies).
"""
import argparse
import json
import shutil
import sys
from pathlib import Path

from filmroom import (APP_ROOT, DATA_DIR, DB_DEFAULT, RESOURCE_ROOT,
                      OperatorConfigError, connect, operator_value,
                      resolve_stored_path)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--db", type=Path, default=DB_DEFAULT)
    ap.add_argument("--event", required=True)
    ap.add_argument("--drive-folder", required=True,
                    help="folder name under the mount base on the Drive mount")
    ap.add_argument("--mount-base", type=Path,
                    help="archive mount dir containing the folder (default: operator "
                         "config archive_mount_base; e.g. Photography/Clients/club-one "
                         "for client events)")
    ap.add_argument("--stream-map", type=Path,
                    help="stream-map JSON from ingest-video-local.ts (gallery gate)")
    ap.add_argument("--execute", action="store_true",
                    help="actually repoint + delete; default is dry-run report")
    args = ap.parse_args()

    # The File Provider mount accepts writes even when the Drive app is not
    # running (caught 2026-07-19: 20 GB staged locally, zero bytes in cloud).
    # Mount presence is STAGING, not upload — refuse to treat it as proof
    # unless the sync engine is at least alive, and say so either way.
    import subprocess
    drive_up = subprocess.run(["pgrep", "-f", "Google Drive"],
                              capture_output=True).stdout.strip() != b""
    if not drive_up:
        sys.exit("Google Drive desktop is NOT running — nothing on the mount is "
                 "syncing. Start it (open -a 'Google Drive'), wait for upload, "
                 "and verify the folder in the Drive web UI before cleaning.")
    try:
        mount_base = args.mount_base or Path(operator_value("archive_mount_base")).expanduser()
    except OperatorConfigError as e:
        sys.exit(str(e))
    print("note: gate 1 verifies the local mount replica; confirm the folder is "
          "visible in the Drive web UI (cloud) before trusting --execute.")
    mount = mount_base / args.drive_folder
    con = connect(args.db)
    rows = [dict(r) for r in con.execute(
        "SELECT id, path FROM sources WHERE event_name = ? AND mode = 'per-play'",
        (args.event,))]
    if not rows:
        sys.exit(f"no per-play sources for event {args.event!r}")
    local = [r for r in rows if not Path(r["path"]).is_absolute()]
    if not local:
        print("sources already repointed off local disk — nothing to do")
        return

    # Gate 1 — every local raw present on the mount, sizes matching.
    # Drive copies may carry variant names (Club One delivery: '<stem>.MP4_compressed.mp4').
    def on_mount(name):
        stem = Path(name).stem
        for cand in (name, f"{stem}.MP4_compressed.mp4", f"{stem}.MP4", f"{stem}.mp4"):
            if (mount / cand).exists():
                return mount / cand
        return None

    missing, mismatched, resolved = [], [], {}
    for r in local:
        lp = resolve_stored_path(r["path"])
        if not lp.exists():
            continue  # already gone locally
        mp = on_mount(lp.name)
        if mp is None:
            missing.append(lp.name)
        elif mp.stat().st_size != lp.stat().st_size:
            mismatched.append(lp.name)
        else:
            resolved[r["id"]] = mp
    print(f"gate 1 — raws on Drive ({mount.name}): "
          f"{'PASS' if not missing and not mismatched else 'FAIL'}"
          f"{' · missing: ' + str(missing[:5]) if missing else ''}"
          f"{' · size-mismatch: ' + str(mismatched[:5]) if mismatched else ''}")

    # Gate 2 — gallery upload covers the deliver dir
    deliver = DATA_DIR / "deliver" / args.event
    gallery_ok = True
    if deliver.exists():
        manifest = deliver / "album" / "manifest.json"
        files = [c["file"] for c in json.load(open(manifest))["clips"]] if manifest.exists() else []
        if not args.stream_map or not args.stream_map.exists():
            gallery_ok = False
            print("gate 2 — edits in gallery: FAIL (no --stream-map; run ingest-video-local.ts first)")
        else:
            sm = json.load(open(args.stream_map))
            # staged uploads rename files to the gallery pattern — map through it
            umap_path = deliver / "upload" / "upload-map.json"
            umap = json.load(open(umap_path)) if umap_path.exists() else {}
            def uploaded(f):
                names = (f, Path(f).stem, umap.get(Path(f).stem, ""))
                return any(n in sm or Path(n).stem in sm for n in names if n)
            absent = [f for f in files if not uploaded(f)]
            gallery_ok = not absent
            print(f"gate 2 — edits in gallery: {'PASS' if gallery_ok else 'FAIL · not in stream-map: ' + str(absent[:5])}")
    else:
        print("gate 2 — edits in gallery: n/a (no deliver dir)")

    if missing or mismatched or not gallery_ok:
        sys.exit("holding — gates failed, nothing deleted")

    dirs = sorted({resolve_stored_path(r["path"]).parent for r in local
                   if resolve_stored_path(r["path"]).exists()})
    if APP_ROOT.resolve() != RESOURCE_ROOT.resolve():
        protected = [d for d in (*dirs, deliver)
                     if d.resolve().is_relative_to(RESOURCE_ROOT.resolve())]
        if protected:
            sys.exit("refusing cleanup under signed app resources: "
                     + ", ".join(map(str, protected)))
    freed = sum(f.stat().st_size for d in dirs for f in d.rglob("*") if f.is_file())
    freed += sum(f.stat().st_size for f in deliver.rglob("*") if f.is_file()) if deliver.exists() else 0
    plan = (f"repoint {len(local)} sources -> {mount}/ · delete "
            f"{', '.join(str(d.relative_to(APP_ROOT)) for d in dirs)}"
            f"{' · delete ' + str(deliver.relative_to(APP_ROOT)) if deliver.exists() else ''}"
            f" · frees {freed / 1e9:.1f} GB")
    if not args.execute:
        print(f"DRY RUN — would: {plan}\nre-run with --execute to apply")
        return
    for r in local:
        target = resolved.get(r["id"], mount / Path(r["path"]).name)
        con.execute("UPDATE sources SET path = ? WHERE id = ?", (str(target), r["id"]))
    con.commit()
    for d in dirs:
        shutil.rmtree(d)
    if deliver.exists():
        shutil.rmtree(deliver)
    print(f"done — {plan}")


if __name__ == "__main__":
    main()
