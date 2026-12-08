# Decision 0046 — Separate checkpoint byte identity from checkpoint acceptance

Date: 2026-07-25
Status: accepted for `codex/film-room-checkpoint-provenance`
Product base: `4d7a082331a0686c5b685716dcd936b140594729`

## Context

Decision 0045 froze exact source revisions but correctly left every downloadable
checkpoint unreviewed. Official GitHub release metadata provides asset IDs,
names, sizes, timestamps, and URLs for the candidate files, but its asset
`digest` field is null. Repository license files are present at the exact
release tags, but neither release provides a checkpoint-specific license,
model card, training-data revision, or redistribution conclusion.

Four public assets were downloaded only to disposable local temporary storage:

- D-FINE-N COCO:
  `41973938d2784d38a9836990d805b8392855ebf611aba55f0f7add90e110744c`
  (`15,489,558` bytes);
- D-FINE-S Objects365:
  `b96e35e5aef3dfe4853b76efa7ac8d02179fedcf60f6f3cfb0e69b29399b71a2`
  (`43,301,094` bytes);
- D-FINE's HGNetV2-B0 stage-1 asset:
  `70a372e8cbc59b34c5da2943261ecb633faf304a58e7e05461a27bd8d8b7f3d1`
  (`7,555,621` bytes);
- YOLOX-Tiny COCO:
  `9de513de589ac98bb92d3bca53b5af7b9acfa9b0bacb831f7999d0f7afaee8f0`
  (`40,755,013` bytes).

All four are ZIP-based PyTorch containers containing a `data.pkl`. No pickle,
framework, tensor, model, or checkpoint code was loaded. Only file hashes,
sizes, ZIP central-directory metadata, and safe member paths were inspected.

## Decision

1. Record exact public release-asset identities and locally measured hashes in
   `research/vision-models/checkpoint-assets-v2.json`.
2. Treat those hashes as mechanical local observations, not upstream digests.
   GitHub published no digest for these assets.
3. Keep repository-tag license files separate from asset acceptance. A
   repository Apache-2.0 file does not establish checkpoint-specific scope,
   training-data rights, derived-weight redistribution, or a legal conclusion.
4. Never unpickle or load an unaccepted checkpoint during provenance
   inspection. The verifier reads ZIP metadata only, rejects symlinks,
   traversal, encryption, duplicate paths, hash drift, and unsafe expansion,
   and emits a zero-acceptance receipt outside the repository. Its canonical
   manifest digest is bound independently in code and the source registry.
   Each input is opened once without following symlinks, then its type, bytes,
   hash, and ZIP metadata are derived from that same held input. The new receipt
   directory and file are created relative to retained directory handles
   without overwriting an existing path.
5. The D-FINE asset release belongs to `Peterande/storage` tag `dfinev1.0`,
   while the reviewed trainer source is a later exact revision in
   `Peterande/D-FINE`. YOLOX-Tiny comes from source tag `0.1.1rc0`, while the
   reviewed loader is a later exact revision. Compatibility is therefore
   unproven for both families.
6. No checkpoint is accepted, no trainer configuration is emitted, no
   dependency is installed, no model code is executed, and no candidate becomes
   eligible.

## Advancement gates

A later checkpoint-acceptance decision requires:

- a human legal conclusion for the exact asset, repository terms,
  training-data lineage, intended commercial distribution, and derived weights;
- an explicit footage and label-rights authorization for local training;
- a tested dependency and trainer configuration at exact revisions;
- a safe checkpoint-loading boundary appropriate to PyTorch pickle risk;
- D-FINE's explicit two-class Person/Volleyball head mapping, if that arm is
  used;
- source/checkpoint compatibility, conversion parity, real held-out evidence,
  and the remaining Decision 0044 and 0045 human gates.

Until those are satisfied, exact bytes reduce uncertainty but do not grant
permission or establish fitness.

## Primary sources

- D-FINE release assets:
  https://github.com/Peterande/storage/releases/tag/dfinev1.0
- D-FINE source:
  https://github.com/Peterande/D-FINE
- YOLOX release assets:
  https://github.com/Megvii-BaseDetection/YOLOX/releases/tag/0.1.1rc0
- YOLOX source:
  https://github.com/Megvii-BaseDetection/YOLOX
- PyTorch serialization safety:
  https://pytorch.org/docs/stable/notes/serialization.html

## Rollback

Mechanical rollback removes this decision, the checkpoint asset manifest,
metadata-only verifier, tests, and source-registry hash records. It does not
remove a product model or training result because none exists. Disposable
downloaded assets and generated inspection receipts are not repository state.
