# Decision 0061 — bootstrap the real-data campaign without comparator reuse

Date: 2026-07-26
Status: accepted for private local source binding, v2 migration, unreviewed
training-frame preparation, and disposable human calibration only
Repository base: `0b0b3f32887ce9b6fc931207e4d0d47bab7294b5`

## Context

The operator authorized local analysis, human annotation, and model training
for the Film Room-controlled sources discussed in the steering task. The
private authorization record is SHA-256
`097e852229d452454707a2a2251f93ba783f60eded71ecf9734b538d35e3a9b9`
and identifies `auth-film-room-local-vision-20260726`.

The same record leaves validation/test evaluation and derived-weight
distribution undecided and denies third-party transfer. It therefore does not
authorize a locked-test run, uploading footage or labels to a model provider,
shipping weights, or bundling a trained detector.

The frozen v1 manifest corrects an earlier planning assumption:

- `event-train-01` is `event-03`, 234 available clips and 432 prepared
  frames;
- `event-validation-01` is `bell-pepper-2026`, 113 available clips and 216
  prepared frames; and
- `event-test-01` is the locked `jpo` holdout, 138 available clips and 216
  prepared frames.

The operator additionally identified `event-05` and other Club One tournament
footage for local use. A private assignment manifest, SHA-256
`2639da070b2e2c43f9fe62cc6ff2308423c45490762c582f2fdcf1f37dc7e93f`,
assigns `event-05` to `event-train-02` and the separate second Club One source to
`event-train-03`. Their portable source identities are distinct from each
other and from the locked sources. The independence basis is the
operator-designated separate tournament folders plus those distinct byte
identities; this is not a claim that an agent independently authenticated the
real-world event history.

## Exact private source bindings

The tracked redacted registry is SHA-256
`9fadfec3c9eee227f640dbd9473837eaf029ed4263157e23287faa02854d13b3`
and binds these private receipts without recording absolute paths or media
ledgers:

- `event-train-01`: receipt
  `47fe885e956cf9fe1a2a47cad144a72c6cf16ee06e32fbdfbfb922d5e11bd121`,
  portable identity
  `5600592726bc6785ae981ed61dcb5075600a792a49660d6b8315fee6f8e65631`;
- `event-train-02`: receipt
  `cc8d09dc5adae6106c4e9edf70148bb73e4395adb1539cd63a7d6aa60c676e08`,
  portable identity
  `e6fa43484e2c9d6cd90ff114322edea08333aa621bd3201826982b6a85417d01`;
- `event-train-03`: receipt
  `f0b7b2505432ea04bbc42cc18f6cf364c5af30dad818ac1389934253d0990916`,
  portable identity
  `73f4f92cd41097a1d473a7dc3651647889adfec7df98016280257726bc291fa7`;
- `event-validation-01`: receipt
  `457ab1aa48657fec9347e369ba787d2294c959a7d9200d2952ab1d823485668c`,
  portable identity
  `5f679189b65ddd1db6540b4d6124f9ce4ee62a044cdb1eefb4649d9b78889828`;
  and
- `event-test-01`: receipt
  `a318f98c27b1dc75ec46795ea596aee18012df9e69b7e414a2b61dc938c1250a`,
  portable identity
  `6addf8b826a8897035b66cfbefe31023847a0f9111c41f30967d36532b01d208`.

That second source contains 133 portrait H.264/Rec.709 clips totaling
4,017,425,235 bytes and 4,943.472824 seconds. Hydrating those cloud-only files
showed that macOS File Provider can change `ctime` while the content is read.
The original inventory guard rejected this correct hydration as a source
mutation.

## Decision

1. Keep the five event assignments split exactly as listed above. Never use
   Bell Pepper or JPO as training data. JPO remains the locked test event.
2. Permit a stable private event label to differ from its Drive/export folder
   name. The label is explicit, path-redacted, normalized, and checked against
   the authoritative assignment manifest; it grants no rights and cannot move
   an event across splits.
3. Probe FFmpeg media through the `fd:` protocol over the same pinned
   no-follow descriptor used for hashing. Exclude `ctime` from the stable
   metadata tuple because File Provider may change it during hydration.
   Preserve device, inode, size, modification time, membership, regular-file,
   and no-symlink checks, and re-hash every source member at the end of the
   event so residency changes cannot launder changed bytes.
4. Bind all exact assignments in the tracked redacted source registry. Private
   authorization, paths, media ledgers, extracted frames, annotations, and
   model artifacts remain ignored and local.
5. Migrate the pristine 864-frame v1 pool to new v2 annotation stubs only.
   Import no v1 labels or comparator detections. Preserve the private salted
   180-frame blind subset and all validation/test boundaries.
6. Add `event-train-02` and `event-train-03` with no Ultralytics or incumbent
   inference. Select exactly 24 clips per event, eight from each duration
   third, then use the already documented apex/play-end/post temporal
   fallbacks. Normalize only the extracted JPEG edge size. Produce 72
   unreviewed frames per event with empty v2 annotation stubs.
7. Stage the complete expansion before publication, refuse overwrite or
   partial reuse, bind both private receipts and the assignment/registry
   hashes, and roll back moved outputs if manifest publication fails.
8. Keep `campaign_ready`, `calibration_complete`,
   `human_annotation_complete`, `training_started`, and
   `production_cutover_eligible` false.
9. Prepare the separate 30-frame calibration workspace only after three
   training events exist. It must contain exactly 10 frames per event and 10
   per phase, use only the train split, and remain unreviewed.

## Mechanical results

The untouched historical frame lineage replayed exactly from local proxies:
432 of 432 Event Three training frames and 216 of 216 Bell Pepper validation
frames reproduced their frozen JPEG SHA-256 values.

The private v2 pool now contains 1,008 unreviewed frames:

- train: 576 (`event-train-01`: 432, `event-train-02`: 72,
  `event-train-03`: 72);
- validation: 216 (`event-validation-01` only); and
- test: 216 (`event-test-01` only).

The expansion receipt is SHA-256
`7e6381d3aa0a055e996dc23f41bf3a5fc90b9d56005b1582b778a1116e17a94c`.
The resulting private v2 manifest is SHA-256
`da0ef1b0fd06541e50837c13a468122cf6f462145f270bdf0273b2717684d518`.

The separate calibration manifest is SHA-256
`94f845e77a08b39ca5d13f15a06ea1f6764b806f8161bad09f1207843c6bad0c`.
A visual sanity review found indoor, outdoor, portrait, landscape,
ball-present, no-ball/occlusion, and small-subject cases. One heavily
obscured post frame is retained as useful ignore/uncertainty policy material,
not represented as an easy positive.

A read-only loopback encounter loaded the exact calibration workspace as 30
unreviewed frames with no-store, same-origin, frame-denial, and restrictive
CSP headers. The listener was then terminated and verified absent. No attempt
or label was submitted.

## Remaining human gates

This decision does not satisfy:

- two real, distinct humans completing the 30-frame calibration;
- human reconciliation and approval of the ontology examples;
- full primary annotation, blind IAA, independent verification, or
  adjudication;
- validation/test evaluation authorization;
- ball-density target approval or model-selection criteria;
- any real YOLOX training run, five-run comparison, checkpoint acceptance,
  locked-test use, Core ML packaging, product parity, or cutover;
- third-party transfer or derived-weight distribution rights.

Agent tests, frame hashes, source receipts, and the visual sanity pass are
mechanical or synthetic evidence only. They cannot become human annotation,
independent-verifier, model-quality, or product-readiness receipts.

## Rollback

Tracked rollback removes this decision, the training-event expansion tool and
test, the File Provider inventory repair, the expanded redacted registry, and
the README changes.

Private mechanical rollback removes the newly prepared v2 and calibration
directories and the new private assignment/source receipts. The original v1
pool, raw sources, historical proxies, locked validation/test assignments, and
the frozen base branch remain unchanged.
