# Illinois BIPA and pose data — does our CV pipeline implicate it?

**2026-07-20** · Research, not legal advice. Statutory text below was fetched in-session directly from the Illinois General Assembly (`ilga.gov`, HTTP 200) and is quoted verbatim — not paraphrased from commentary, and not recalled from memory. Relevant because 630 Volleyball is Chicago-area and our pipeline runs person detection plus **pose estimation** on video of minors.

## The definition is a closed list, and we are not on it

740 ILCS 14/10, verbatim:

> "Biometric identifier" means a retina or iris scan, fingerprint, voiceprint, or scan of hand or face geometry. Biometric identifiers do not include writing samples, written signatures, **photographs**, human biological samples used for valid scientific testing or screening, demographic data, tattoo descriptions, or **physical descriptions such as height, weight, hair color, or eye color**.

Five enumerated identifiers: retina/iris scan, fingerprint, voiceprint, hand geometry scan, face geometry scan. **Body-keypoint / pose geometry is not among them**, and the definition is a closed enumeration rather than an open-ended "including but not limited to" formulation. Photographs and physical descriptions are affirmatively excluded.

The second definition adds an independent limit:

> "Biometric information" means any information, regardless of how it is captured, converted, stored, or shared, based on an individual's biometric identifier **used to identify an individual**.

Two things must both be true for BIPA to bite: the data must be one of the five identifiers, **and** it must be used to identify an individual. Our pipeline fails both tests. It extracts shoulder/wrist/nose keypoints to compute "celebration energy" (mean raised wrists per frame), reduces them to aggregate numbers, and never attempts identity. The substrate's design already forbids the identity step — `schema.sql` records that detectors write team *sightings* only, "AI never creates a team or names a player."

**Honest caveat.** The closest brush is "scan of face geometry": our COCO pose model includes a nose keypoint. A single nose coordinate at 720x1280 used for limb-position math is not a facial-geometry scan for identification, but this is the one place where a plaintiff's theory would start. It is a weak theory against a closed list plus a use-to-identify requirement — not a zero.

## What applies if it did apply

- **Sec. 15(a)**: written, publicly available retention policy with a destruction schedule — destroy when purpose is satisfied or within 3 years of last interaction, whichever is first.
- **Sec. 15(b)**: informed written consent before collection.
- **Sec. 20 (private right of action)**: $1,000 liquidated per negligent violation, **$5,000 per intentional or reckless violation**, plus attorneys' fees and injunctive relief. The fee-shifting and per-violation structure is why BIPA drives class actions — the exposure is not the individual claim.

That damages structure is the reason to keep the analysis on the correct side of the line deliberately rather than accidentally.

## Practical posture

Not gates — risk-reduction that costs nearly nothing and is mostly already true:

1. **Keep identity out of the CV layer.** Already architectural (ADR-0002, the sightings/resolution split). Do not add face recognition or player-naming to the detector layer; if player naming ever lands, it arrives consent-gated as the photography repo does it.
2. **Don't persist raw keypoints.** Track sidecars (`.npz`) already live in gitignored `data/analysis/`; features reduce to aggregate numbers in the DB. Worth an explicit retention practice now that a client is involved.
3. **The publishing side is the bigger question, and it is not BIPA.** BIPA governs biometric collection; publishing minors' images to public channels is governed by the club's media releases. Confirm that 630's release covers (a) a third-party contractor and (b) social publication — that's a document to read, not a law to research.
4. **Attorney review before commercial deployment**, not before continuing to build. The statutory reading above is clean on its face, but a solo operator taking money to process minors' footage in Illinois should have a real attorney confirm it once — cheap relative to $5,000-per-violation exposure.

## Bottom line

BIPA reads clearly as not covering pose/body keypoints that are never used to identify anyone. The larger youth-footage risk for this product is **release scope on publishing**, not biometric collection — confirmed by the release research below.

---

# Release scope — the actual risk, researched 2026-07-20

Twelve governing-body and club documents fetched and text-extracted. Research, not legal advice; the capture-vs-use distinction in point 1 is the one worth an attorney's eye.

## 1. Not one American form names a contractor

Zero hits for "contractor," "subcontractor," "photographer," or "acting under" across USA Volleyball, AAU, JVA, and two independent clubs. **A subcontractor's coverage is inferential, not written.**

**USA Volleyball's clause is two separate grants, and conflating them gives the wrong answer** ([2024-25 use agreement](https://usavolleyball.org/wp-content/uploads/2023/03/2024-25-Use-Agreement-Release-of-Liability11062024.pdf), verbatim identical across three forms including the junior-specific one):

- **Who may record**: "during USAV and/or RVA sanctioned events, **by USAV/RVA's authorized representative**"
- **Who may use**: "full right and license to use, **and to authorize third parties to use**"

A photographer engaged by a *club* is not self-evidently "USAV/RVA's authorized representative" — the club is a separate entity from the region and the national body. The release authorizes USAV/RVA's own reps to capture, and permits third-party *use* of footage already lawfully captured. Do not read "authorize third parties to use" as "subcontractors are covered."

**AAU's media grant has a broken cross-reference** ([national policies §L](https://image.aausports.org/codebook/national_policies.pdf)): it points at §C.1 for its releasee definition, but §C.1 is *Mediation*. The actual "Releasees" definition (§F.1) is a *liability* definition listing AAU, districts, hosts, premises owners, agents, sponsors — a club-hired photographer is in neither list.

**Club-level forms are worse.** Rolling Thunder VBC (Buffalo Grove, IL — Illinois-governed, Chicago-area) grants media rights in fourteen words dropped mid-liability-release: *"Permission is also given to use my child's photo, video or endorsement for promotion."* No grantee, no capture authorization, no enumerated uses, no revocation. Top Flight VBC is instructive in the opposite direction — it **waives** rights in images but never **grants** permission to take or use them; its "the producers" is an orphaned term copy-pasted from a commercial model-release template with the grant paragraph dropped. That club holds a waiver of remedies and no license.

## 2. JVA is the exception, and it is the template

[JVA's code of conduct](https://jvavolleyball.org/about/code_of_conduct/) (updated 2026-05-06) is the only document in the corpus that names a third party and bounds its rights. Its streaming partner gets a **limited right** — streaming, archival access, and "**player profile clips and highlight functionality within its platform**" — and **may not** use footage for commercial purposes outside that platform "without obtaining its own separate written consent and model release from the individual(s) depicted," with the burden explicitly on the partner.

That enumerated use is essentially our use case, and JVA fences it inside the partner's own platform.

JVA also runs a [credentialing regime](https://jvavolleyball.org/jva-media-credential-policy/) that contemplates our exact role: credentials "may also be issued to Content Creators working on behalf of a volleyball club." It requires an annual application **plus a background screen**, is event-specific, non-transferable, and revocable; default use is editorial only; commercial sale to families is allowed only if declared on the application; and there is a **flat prohibition on broadcasting or live-streaming** by credential holders.

## 3. Social/promotional use is granted broadly — but there is no opt-out anywhere

JVA is the most explicit, and it is **presence-based implied consent**: entry "constitutes your consent to be photographed... for any purpose whatsoever in perpetuity," including "websites, in social media, news media, advertising and through commercial photo galleries." No signature; the only way out is not entering.

**No US opt-out mechanism exists in any of the five organizations.** Every grant is bundled into registration as a condition of participation, perpetual and irrevocable. No opt-in checkbox, no opt-out box, no exclusion tracking. The single revocation path in the entire US corpus is a JVA email address for removing a photo from their gallery.

**Caution against a tempting misread**: USAV's "I understand I can withdraw consent at any time" is scoped to **medical treatment** by athletic trainers, not to the media clause. Do not let it bleed over.

By contrast, UK safeguarding bodies treat exclusion as operationally mandatory — **best practice, not US law**, but the contrast is the finding. [The FA](https://www.thefa.com/-/media/thefacom-new/files/rules-and-regulations/safeguarding/section-8/8-3-photographing-and-filming-children-colour-version.ashx) requires organizers to ensure photographers "can identify (or be informed about) which children should not be subject to close-up photography," suggesting "a recognisable badge, sticker or wristband." The [NSPCC CPSU](https://thecpsu.org.uk/help-advice/topics/photography-and-filming-in-sports-and-activities/) requires that consent "must be positively given" and "must be recorded" — while conceding the practical limit: once an image is published "it will be very difficult to recall it if consent is withdrawn." Retraction is a workflow, not a database flag.

The FA's don't-list item 2 — "**use player profiles with pictures and detailed personal information online**" — sits uncomfortably close to what a highlight product produces by default. Their stated rationale is that photo plus full name makes children more easily identifiable to third parties.

A mechanical term sweep across all twelve documents returned **zero** hits for biometric, facial recognition, artificial intelligence, machine learning, automated, algorithm, BIPA, or training data. USAV's "now existing or hereafter developed" is *format* futureproofing (film → video → digital), not automated-processing consent. Given the BIPA finding above this matters less as compliance risk and more as evidence that nobody drafting these contemplated the processing model.

## 4. Product implications — three, and the consent gap should be named now

**(a) Per-player consent flag defaulting to UNKNOWN, not granted.** The product has no consent model at all. Opt-out is standard safeguarding practice with no US tracking mechanism, so "unknown" is the honest default — and it forces the question to be asked once per club rather than never.

**(b) An exclusion list that reaches the PUBLISH step, not just the roster.** The FA's wristband system exists because the photographer must know at *capture* time; our software analog blocks a clip from export when an excluded player appears. This is harder than flagging a roster row: **a rally involves twelve players, so excluding one person may mean suppressing the whole clip.** That is a genuine design problem, not a checkbox — and it interacts with our substrate's deliberate refusal to identify players (ADR-0002), since exclusion-by-identity is the one place identity would be required.

**(c) A publication gate distinct from the review gate.** JVA's streaming-partner clause and the FA's "use an image for something other than that which it was initially agreed" both draw the line at **destination**, not content. Internal team review, family-facing delivery, and public social posting are three permission levels over the same footage. The forms distinguish them; the product currently does not.

## What a careful operator confirms with the club

1. **Which release families actually signed** — the club's own form, or only the USAV/AAU membership agreement. Different instruments, different grantees; clubs likely assume national membership covers club marketing, and it does not obviously.
2. **Whether that form names agents or contractors.** On this evidence it does not. Cheap fix: get named as a designee, or take a written authorization from the club.
3. **Whether any family has opted out**, and in what form that list exists — with no US mechanism, if it is tracked at all it is informal.
4. **Whether any player is under a safeguarding restriction.** The FA treats this as categorically different from ordinary opt-out; those images should not enter the public domain at all.
5. **Whether names may be published with images**, and at what granularity — full name, first name plus last initial, or jersey number only.
6. **Credentialing at JVA-sanctioned events**, including the background screen and whether commercial sale to families was declared.

## Retrieval failures, stated plainly

1st Alliance / Lions Jrs (Chicago) summer camp release could **not** be retrieved (403 across four CDN hosts); its search-snippet summary is unverified and is not treated as that club's policy. AAU's in-flow membership application text sits behind an application flow and was not retrieved — only the governing codebook. Chicago Elite's policies page returned a JS shell. The Great Lakes Region (the USAV region covering Chicago) routes registration through SportsEngine and contains **no independent media clause**, inheriting national boilerplate — a finding rather than a gap: there is no Chicago-specific regional layer to comply with.
