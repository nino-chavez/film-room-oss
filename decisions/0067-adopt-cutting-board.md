# Decision 0067 — adopt Cutting Board as the product name

Date: 2026-08-11
Status: accepted. The operator locked the name on 2026-08-11. This supersedes
the hold in [Decision 0066](0066-naming-hold-and-buyer-evidence-route.md), which
kept `Film Room` as an internal codename pending further evidence.

## Decision

The product is **Cutting Board**.

Working descriptor, unchanged by the name:

> Review, sort, and select video before you edit. It puts promising clips first.
> You decide what to keep. Then it prepares your choices for editing.

## Why this name

It came from the operator, and it was the first candidate in six rounds and
roughly fifty eliminations to survive a first hearing — the gate that killed
Momentset, Sourcehand, the abstract slate, and Footage Prep.

It fits the stage precisely. The kitchen analogy in
`docs/launch/naming/03-category-bearing-direction.md` puts the editor at the
stove and this product at prep; a cutting board is the one object in that
metaphor that never cooks. That matches the operator's own plain description of
the job — the sorting table between the camera and the editor.

It also clears the two gates that actually kill names, because it is two
ordinary words with no invented sounds and no word boundary to guess at. And it
clears the structural trap that killed `Film Room`: no coaching or scouting
inference, and no exact-name collision in video or media — the only App Store
matches are woodworking tools.

## Accepted with two risks open

Recorded so neither is discovered later as a surprise:

1. **`Cutting` means editing in video.** `00`'s constraint 4 warns against a
   mark that cues a finishing editor. The product does trim, and a board is prep
   rather than stove, but this remains the most likely misread.
2. **Search dilution is permanent.** A household object will dominate results
   forever. Under the giveaway posture in Decision 0065 this is a minor cost
   rather than a revenue drag — the tool spreads by word of mouth, not search —
   but it cannot be undone later.

**Legal clearance has not been obtained.** `00` and `0066` both require
professional clearance before renaming public surfaces, and this decision
proceeds without it on the operator's direction. Free distribution still
infringes if a mark collides. Clearance should still be run; adopting the name
does not retire that item.

## What changes, and what deliberately does not

The rename seam already exists in the code, and its hazards were found by a
2026-07-26 dry run rather than guessed. That work sets the boundaries below.

### Changes now

| Surface | Mechanism |
|---|---|
| `APP_NAME` in `pipeline/filmroom.py` | the single display-name source |
| `productName` in `tauri.conf.json`, `APP_NAME` in `src-tauri/src/main.rs` | the two shell copies the code comment names |
| 16 files using `{{APP_NAME}}` | follow automatically, no edit |
| Landing site copy | rewritten under the new name |
| Documentation describing the product in the present tense | edited |

### Does not change, and each has a reason

- **Bundle identifier `com.filmroom.shell`.** Persisted identity. The installed
  app keeps its library, config, and jobs under that path, so changing it
  orphans every existing install — including the imported `Club One` event. Identity
  migration is a separate decision with a data-migration plan attached.
- **`decisions/` and `docs/provenance/` — 93 files.** These are the historical
  record. They say `Film Room` because that is what the product was called when
  they were written. Rewriting history to match a new name is the same error as
  recomputing a verification hash to fit a rename.
- **The published DMG and its R2 keys.** Hash-bound and already distributed.
  The name changes on the next release, not retroactively.
- **`CONFIRM_WIPE`**, currently `DELETE LOCAL FILM ROOM DATA`. It derives from
  `APP_NAME`, so it changes automatically — but it is a phrase users are told to
  type. Any help text quoting the old phrase must move in the same change.

### One fork the code already priced

`pipeline/serve.py` pins the sample event name rather than deriving it, and
documents why: the event name is rendered in the Library monitor line, so a
fresh install of a renamed product would show an event still carrying the old
brand. The two options and their costs:

- **(a) keep it pinned** — every future install shows `Film Room Sample`
  forever;
- **(b) derive `f"{APP_NAME} Sample"`** — correct for new installs, but an
  existing install's sample stops matching the practice-guide comparison and
  degrades to an ordinary event.

**Take (b).** The cosmetic degradation affects current beta users only, and the
population is small enough to name; a permanently wrong brand on every future
install is the worse trade.

## Sweep order

Each phase is verifiable before the next begins.

1. **Flip the three name sources.** `APP_NAME`, `productName`, `main.rs`. Run
   the suite: `test_runtime_paths.py` guards hardcoded names and will report
   what the templating missed.
2. **Fix what phase 1 surfaces.** Hardcoded occurrences in live surfaces only.
   Add nothing to the rename checklist without reading why it is hardcoded.
3. **Apply the sample-event fork**, with a note in the help text.
4. **Rewrite public copy** — landing site, README, product-facing docs.
5. **Recapture visual baselines and brand artwork.** Every screenshot shows the
   old name. This is a real capture against the app, never a manifest re-hash —
   the visual bundle is already unbound pending the operator's verdict, and this
   adds to that batch rather than resolving it.

   **A rename has three layers, and only the first is greppable.** Found the
   hard way on 2026-08-11, when the operator spotted an `FR` monogram on a page
   that had already been declared renamed:

   | Layer | Example | How it is found |
   |---|---|---|
   | Words | "Film Room" in copy | search |
   | Initials and monograms | `FR` in the header mark, `CONFIRM_WIPE` phrasing, file and directory names | search, but only if you think to search for the abbreviation rather than the name |
   | Baked pixels | `og-current.png` carried **FILM ROOM** in large type with the old tagline | **no search reaches it** — someone must look at the rendered artifact |

   The third layer is the dangerous one, because a social card renders wherever
   the link is shared while the page itself reads correctly. Phase 5 is not
   finished when the screenshots are retaken; it is finished when every image
   that contains type has been opened and looked at.
6. **Rebuild and republish** the signed DMG under the new name, with a fresh
   notarization and a new hash-bound key.
7. **Rename the public repository** last, once the product it contains agrees
   with it.

Phases 1–4 are reversible. Phase 6 mints a new distributed artifact and phase 7
changes a public URL, so both should follow a working, verified phase 5.
