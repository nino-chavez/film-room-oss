# Native packaged-shell audit receipt

Date: 2026-07-22
Result: PASS for native first-run, startup isolation, Help, trust, backup/restore,
clean reopen, and safe local-data exit; assisted beta remains blocked
Artifact: `apps/shell/src-tauri/target/release/bundle/macos/Film Room.app`

## Outcome

The native audit found and repaired three launch blockers that the staged browser
matrix did not expose:

1. A fixed service port let a new shell accept a stale Film Room listener and
   open the wrong profile. Launches now use a dynamic port and a child-specific
   readiness token written only after bind.
2. Internal Help links requested a new tab that the packaged WebView did not
   create. They now navigate within the app.
3. Boot rendered hidden Handoff content with side effects, silently launching a
   job after a sample Keep. Hidden-surface preparation is now side-effect free;
   Handoff work begins only when the operator opens Handoff.

The final exact candidate then completed sample → Keep, normal quit, reopen on a
new port, and displayed `activity — idle` with zero job rows before and after the
reopen. The approved disposable exit wrote a verified four-file exit package,
deleted its database/configuration/media, preserved external source and
finished-work sentinels, and quit without a remaining service or readiness file.

## Artifact identity

- Native executable SHA-256:
  `e85bf3016ccfdc9800d41c844770d530ac456d02c404e52f85bd0fcf0d4e783a`
- Final packaged `app.html` SHA-256:
  `d49d120b75cc835bbfb1344b75d9f77e1ce5054222e1d17f0f8d88f95fb079ac`
- Final packaged `setup.html` SHA-256:
  `6258b7ddded159e18dda00b143a9184c6ddb4d04ba09d6115ae6b4fb407455a2`
- Final packaged `serve.py` SHA-256:
  `6d5cb1266650bf82c18a4ab466fa75045be524c5a4d00ee05585816556b0fe11`
- Exit package SHA-256:
  `b7e6340ba428d62a552dc882515e498b50eec92d990669273f3c8774ba6f4f1f`

The app remains ad hoc signed. This is product/package evidence, not a
distribution or Gatekeeper receipt.

## Observations

| Journey | Native observation | Result |
|---|---|---|
| First launch | Fresh disposable profile opened Setup on its own loopback port; recommended sample fork and machine checks were readable. | PASS |
| Activation | Visible sample control landed directly in Review; 16:9 media played; `p` saved Keep and changed progress to `1/1 decided`. | PASS |
| Startup isolation | Exact candidate used ports 49950, 50706, 51006, 52014, and 52100 across launches; it never attached to the observed stale service on 8766. Occupied-port readiness contract passed. | PASS |
| Startup recovery | A copy-on-write final-candidate copy with only its copied Python entry disabled opened the branded recovery window, wrote the diagnostic to the disposable profile, started no child/listener, preserved work, and quit cleanly. | PASS; diagnostic specificity is tracked as VS-028 P2 |
| Help/trust | Setup and main-header Help opened in the same native window. Release Information stated compatibility, local/network behavior, beta limits, diagnostics sensitivity, and FFmpeg evidence location. | PASS for pointer path; full keyboard/VoiceOver human receipt remains open |
| Resize | Native Review and Ingest were narrowed without document-level horizontal clipping in the captured states. | PARTIAL; exact minimum and all required states remain open |
| Backup/restore | Native backup downloaded and hashed. Keep was changed to Reject; restore created a rollback archive and returned Keep after required quit/reopen. | PASS on the immediate predecessor; repeat on the byte-exact final app remains open |
| Clean reopen | Final candidate had zero job rows before quit and after reopen; Activity remained idle. | PASS |
| Exit | Final candidate named the destination and deletion scope, required the full phrase, wrote the exit archive, removed local app data, and preserved external sentinels. | PASS |
| Normal quit | Parent, child listener, and readiness marker were absent after quit. | PASS |

## Evidence boundary

The machine receipt is
`tests/visual/receipts/native-package-audit.json`. It binds every screenshot to
the packaged `app.html` candidate that produced it. The final-candidate clean
reopen and exit images are exact. Setup, Help, Release Information, and restore
images came from the immediate predecessor; the only later app change gated
Handoff auto-build, leaving those surfaces and lifecycle code unchanged. This
lineage is recorded rather than presented as byte-identical evidence.

The real operator profile was never used for the audit. Its before/after hashes
remain:

- `filmroom.db`:
  `95efdb74ec3a1e3ac8304987946fa367f7f0879fff7c4e7a863b61b72cbcc465`
- `.window-state.json`:
  `b544f98bf4a8aa9cb219bf300a2ae3b3cf39ede05afd57c4b546ba8a03a18afc`

## Remaining release gates

- Developer ID signing, notarization, DMG, stapling, and Gatekeeper cold install.
- Byte-exact final-candidate restore repeat.
- VoiceOver, actual 200% zoom, and the complete supported-size state matrix.
- A context-cold second operator completing sample, setup-error recovery, and a
  real-footage event without builder coaching.

VS-018 (startup recovery), VS-025 (startup isolation), and VS-027 (hidden
Handoff side effect) are closed by this receipt. Other findings retain their
still-unobserved native or human acceptance clauses.
