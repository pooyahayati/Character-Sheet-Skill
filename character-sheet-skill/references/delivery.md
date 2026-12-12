# Sheet delivery contract

Use Python 3.10+ and a current Pillow build with LittleCMS support for ICC-tagged images. Keep working jobs in their own directories, with job-relative input files. From the skill directory:

```text
python scripts/pack_sheet.py list-profiles jewelry
python scripts/pack_sheet.py list-levels performance
python scripts/pack_sheet.py list-views portrait Master
python scripts/pack_sheet.py view-prompt path/to/job/plan.json rb-face-front
python scripts/pack_sheet.py list-views necklace Master --activity clasp --activity attached-pendant
python scripts/pack_sheet.py prepare path/to/job/plan.json --out path/to/job/proof
python scripts/pack_sheet.py reviewed-proof path/to/job/plan.json path/to/job/proof/SNAPSHOT/review.json
python scripts/pack_sheet.py pack path/to/job/plan.json path/to/job/proof/SNAPSHOT/review.json --out path/to/job/delivery
```

Use the review path printed by `prepare`. The English SVG next to it embeds the exact masters. Open it for the second visual inspection, record the results and run `reviewed-proof`. Present the board returned by that command. It checks the current files and the two inspections independently of the owner's later approval. Use `pack` only after that approval and the delivery request. Keep the same workflow when the user asks for an image preview.

## Private plan

The UTF-8 plan has the following fields. Keep actual user replies in their own language. Use English for every public descriptive field. The script checks required fields, approved status, catalog names, reference coverage and Latin-script display text. A reviewer determines whether the text is actually English and the photographs support the claims.

| Field | Contents |
|---|---|
| `title`, `subject`, `variant`, `version` | Approved English project title and stable lower-case ASCII filename components. Use hyphens inside components, e.g. `portrait-study`, `sitting-a`, `v01`. |
| `route`, `profile`, `purpose`, `intended_use` | Choose the matching catalog route and profile, or an agreed `bespoke` profile. Use `documentary` for sourced views, `design` for a new nonhuman design, and `concept-preview` for an explicitly illustrative reconstruction. The human route supports documentary and concept-preview. |
| `likeness_basis`, `level`, `level_subject`, `level_reply`, `scope_source` | For people and likeness-based avatars record the private basis for likeness use. For every job record the selected level, the owner's actual selection or its unambiguous verbatim clause for this subject, and agreement to the shot list/specifications. Enter `Essential`, `Standard` or `Master`. Set `level_subject` to the exact `subject` slug of the assignment in which this level was chosen. Never copy a decision between subjects. The legacy storage keys `base`, `advanced`, `full` map to those labels respectively. |
| `level_options`, when needed | For a localized or numbered menu, map all three English level names to the distinct literal choices offered. Record the actual chosen option in `level_reply`. A generic initial request, a suggestion or a question about a level does not establish a choice. An explicit request for all three levels supports three plans for this subject. A bare “all three” is ambiguous without its question. Keep an affirmative selection clause in context, never remove a negation, condition or delay. Use separate working and delivery directories for each tier. |
| `subject_conflict`, when found | Record `requested`, `sourced`, `selected`, `field` and the owner's actual `reply`. The affected specification, e.g. `appearance-epoch`, must equal `selected`. Use a literal selection, “Use” followed by that selection, or store the proposed English `option` equal to `selected` and the actual affirmative reply to it. Resolve discrepancies in the anchor and appearance record before continuing. |
| `activities`, `approved_views`, `views` | List the agreed activity keys, or an empty list for none. Ordered view codes, and one master record per code. Use the [human](human-views.csv) or [nonhuman](subject-views.csv) catalog and the [conditional feature table](feature-views.csv) with exact titles. |
| `coverage`, `omitted_views`, `custom_scope_reply` | Catalog coverage enforces the cumulative core and applicable features. Removing an applicable required view needs a custom scope, its code, reason and the owner's actual reply. Use the appearance decision record for a demonstrably inapplicable human detail. A reduced core is labeled **Custom scope (based on the selected level)**. |
| `references`, `photo_checks` | Private reference register with neutral IDs and source descriptions. Assess every supplied photo. A nonhuman factual view can instead be supported by a verified technical source below. Source notes and local paths stay private. |
| `specifications`, optional `credit` | Evidence-bound specifications and approved per-view pixel targets. Preserve source credit in the sheet metadata, exported image metadata and manifest. When the source terms require a visible credit, place it with the relevant specification or in the header. |
| `presentation` | Approved neutral sRGB background, owner's reply, factual English overview and a verified subject palette or agreed omission. See below. |

### Human identity and actual generation prompts

Set `identity_lock` to a job-relative JSON file for the wardrobe variant. It contains `subject`, `appearance_id`, `variant`, a nonempty `anchors` list of assessed photo IDs, and exact English `appearance` and `wardrobe` paragraphs. All tiers for the same look should use the same file. For a legacy job without this record, transcribe the approved appearance and attire from its sources and resolve any new decisions with its owner before creating the next proof.

Set `direction` on each generated, rendered or artist-reconstructed human view. Use `view-prompt` before production. The command validates the input photos, quality records, identity, coverage and pixel targets before a new master exists. Use separate input and future output paths. Submit its full text unchanged, including project, version, look, code, direction, size and studio gray. Keep provider settings separate. Do not specify a second background in `direction`. Save the actual submitted UTF-8 prompt and set the view's `submitted_prompt` to that relative file. Rewriting the fixed description fails verification. The actual generated view must still pass visual comparison. In an illustrative job, list the specific authorized view IDs in the decision's `covers` array. The reviewed snapshot binds identity, outfit, source images, submitted prompts and masters. Changing any of them triggers another proof. Share only the public identity text and prompt fingerprints in delivery.

### Gray background, sections and palette

New plans default to `presentation.layout` set to `landscape` and `presentation.layout_version` set to `3`. An explicitly requested `sectioned` layout or landscape version 1 or 2 requires `layout_reply`. The human appearance checks apply to every layout. Version 3 fits the actual image proportions when choosing rows for objects, jewelry, products and avatars. It gives long specification labels enough room and retains the human performance section order. The specifications and palette occupy about 26.8% of the inner width. The overview, public credit and file mapping are embedded in SVG metadata. Copy that metadata into a standalone raster export. Each panel keeps its title and exact filename. Short `presentation.captions` may use words from the title and code, retaining side and state. Leave out the override when in doubt. The visible origin and evidence labels distinguish a generated illustration from an observed photograph. For a conditional appearance view, use its agreed subject-specific title consistently. See the [appearance decision fields](appearance-details.md#plan-fields).

The table can be composed directly from the recorded specifications. For editorial control, supply `presentation.specification_groups` as a list of groups, each with a public English `basis` and a list of `rows`. Give each row an English `label` and corresponding specification IDs in `fields`. A single-field row uses its specification name with spaces in place of hyphens. Multi-field rows retain a shared heading. Omit `value` to derive it from the approved entries. Any supplied value must match the derived text exactly. Multiple fields retain their names and values. Map every non-pixel field exactly once, including agreed omissions. Verify that labels and headings describe the actual records. Private notes and replies are excluded from public rows. Pixel specifications are shown from the actual masters.

The specifications table can show a concise English `basis_label` for a field, for example “NASA photograph” or “Reconstructed studio image”. Keep the required status and reference or user reply alongside it in the plan. This optional display label appears in the table and manifest. For an exact uniform background confirmed by the owner, set `presentation.background_mode` to `matched` and verify native edges and empty gray areas as described in the presentation guide.

Follow the [presentation guide](presentation.md). For an existing working plan add the actual gray choice and the overview/palette agreement before preparing a new proof. A change invalidates the previous review. Do not assign retrospective approval. A complete example of this plan field is:

```json
{
  "presentation": {
    "layout": "landscape",
    "layout_version": 3,
    "background": "#D6D6D6",
    "reply": "Fictional studio order approves light neutral gray.",
    "overview": "This device has a front grille and one amber dial.",
    "palette": [
      {"label": "Dial finish", "hex": "#CB7545", "basis": "image sample", "view": "dv-working-area-detail", "xy": [680, 720]}
    ]
  }
}
```

Coordinates use the delivered file's top-left origin. Read the actual pixel before recording a value. A `specified color` instead requires a registered `reference` or the owner's `reply`. If a subject palette is undocumented and the user agrees to omit it, set `palette` to an empty list and record `palette_omission_reply`. The chosen studio gray remains visible separately.

Each master must decode as opaque and carry its own neutral background. The verifier checks separated clean patches and samples inside the frame. A whole-body image also needs background above and below mid-frame. For a tight studio crop, identify distributed empty regions via the view's `background_points` in final-image `[x,y]` coordinates. Inspect hair, cutouts, floor, shadows and the entire field visually. For a macro entirely filled by the subject or for a flat artwork, use a lossless PNG with a gray surround. Give its `content_box` as `[left, top, width, height]` and the matching `native_crop` from the source. The verifier compares unscaled native pixels and every pixel of the four margins. A mounted portrait, stance or other whole view must also pass inside the inset. Record the larger final canvas in `pixel_spec`. Preserve the original throughout.

The tool assigns each view to a named route-specific section. For an agreed extra view, or a more precise classification, use one of the route's named `section` values from the presentation guide. The board and manifest preserve the same code, section and independent filename. All public edits, including reassignment or changing the background, require a fresh proof.

### Routes, profiles and additions

Use `list-profiles ROUTE` to see valid profile IDs and feature keys. `list-views PROFILE LEVEL --activity KEY` prints the exact required codes and English names. Repeat the flag for additional features. `activities` in the plan is the same list. For `avatar`, set `avatar_basis` to `original` or `likeness`. For a genuinely unlisted subtype, set `profile` to `bespoke` and supply `profile_definition` with an English `name`, the actual approval `reply` and `tiers` mapping each of Essential, Standard and Master to a nonempty array of its additions. Each entry has a unique `extra-` code, English title and kind. Choose the supported parent route and show all three agreed lists. Bespoke and reduced catalog scopes are visibly labeled.

- For repeated features, use an approved slug per instance, e.g. `condition:rim` or `accessory:belt`. Use `mouth-shape:<rig-id>` with the exact ID for each agreed viseme, including case and underscores. The title, board and manifest preserve that ID. The filename uses a stable safe slug with a distinguishing suffix when normalization changes the ID.
- For earrings and shoes, record whether the order is an asymmetric pair. For a necklace record whether it includes an attached pendant. For earrings, necklaces, bracelets and watches, establish whether a clasp is included. For Master with a clasp, establish whether it has a hinge. Store a `feature_facts` entry for each such key, e.g. `"clasp": {"included": true, "reference": "reverse-photo", "region": "Center fastening on reverse"}` or use the actual `reply` in place of a reference. Select the corresponding activities. Unknown stays pending. Use a reduced scope to omit a feature already established as present.
- For asymmetric pairs select `asymmetric-pair` on shoe or earring. The tool expands the profile and features once per member with stable `-left` and `-right` suffixes and adds a single `add-pair-front`. Both sides require genuine evidence or an agreed original design.
- Clasp details and attached pendants are tier-sensitive. For an earlier explicitly requested feature, include the activity and add its higher-tier catalog code to the ordered list with the exact title. Angles and state changes always require separate files, including open and closed mechanisms and distinct visemes. If a single existing frame already shows an applicable detail fully, ask for agreement, omit the duplicate file and record e.g. `"covered_by": {"add-port-panel-detail": {"view": "dv-working-area-detail", "reason": "Specific visible region", "reply": "Actual scope reply"}}` using real codes. An alias needs a direct visible match in the same subject, adequate native detail and both visual passes. Keep a distinct file for every core view and the whole-pair view.

On legacy human plans that predate profiles or release records, map old view IDs **after** confirming actual angles, recover documented replies, resolve missing fields and prepare a fresh proof. An old level alone cannot establish missing views or owner release.

### Specifications

All routes require size, dimensions with units where applicable, color and finish. Additional keys are listed below. Confirm omission if a field is genuinely irrelevant. A design color or relative model unit does not establish a physical color or measurement.

| Route | Additional specification keys |
|---|---|
| Person | `appearance-epoch`, `laterality` |
| Avatar | `style`, `proportions`, `orientation`. Likeness-based avatars also require `appearance-epoch` and `laterality`. |
| Object | `material`, `orientation`, `specimen-identity` |
| Product | `material`, `orientation`, `model-variant`, `product-state` |
| Jewelry | `material`, `orientation`, `piece-identity`, `construction` |

For a person, supply `size`, `dimensions`, `color`, `finish` (image/appearance treatment), `appearance-epoch` and `laterality`. Add applicable features such as anchored hair, clothing and pose. Physical size and dimensions are independent of pixel dimensions. For a face-only job offer a single explicit omission of irrelevant physical measurements. Do not collect unnecessary measurements. In a documentary job sided views need verified orientation.

Each key is an English slug. Use one decision record per key:

| Status | Required evidence |
|---|---|
| `documented` | English value and a registered `reference` ID. For photos, include the supporting `region`. |
| `user-specified` | English value and actual `reply`. |
| `approved-proposal` | Agreed English value, `reason` and actual `reply` approving this proposal. |
| `approved-omission` | `reason` and actual `reply`. Leave `value` absent or null. |

Each `pixel_spec` points to a dedicated target such as `output-pixels`. Never reuse size, dimensions, another required field or a calibration as a pixel target. Pixel target values are two positive integers, width then height. If the owner selects native resolution, determine each target from the usable source/crop and record the agreement. Other values are English text with units where applicable. A pending decision blocks the affected build. Names and values of public specification entries are printed on the board. Keep permission details, source descriptions and review comments in the private fields.

A photo cited for a specification, feature fact or specified swatch must be assessed, usable for the claim and linked to its visible `region`. A linked appearance detail can supply this region. A rejected capture cannot establish absence, material or color. A technical source must cover the claim in its coverage note. Register a written specification or design brief as its own source. A scale view requires a documented `measured-scale` or `dimensions` record with a positive calibrated value and unit such as “10 mm”. Attach the actual measurement evidence.

For an approved proposal or omission, retain an explicit affirmative answer. If the owner picked a short positive option, `selected_option` can record its exact original wording alongside the matching `reply`. A rejection, question or deferral leaves the decision unresolved. Ask a focused question if the reply is ambiguous. Never supply the owner's answers yourself.

### Photo and master records

The following fragments show the shape of one **fictional** assessed capture and one matching view. Repeat for the actual files and the selected catalog. Replace example observations with actual findings.

```json
{
  "photo_checks": {
    "capture-a": {
      "file": "originals/front.png",
      "status": "usable",
      "shows": ["rp-neutral-front"],
      "quality": "Both eyes and the hairline are resolved under even light.",
      "orientation": "Camera original and the sitting record establish an unmirrored frame.",
      "sides_verified": true,
      "identity": "Matches the subject and outfit of the agreed sitting."
    }
  },
  "views": {
    "rp-neutral-front": {
      "title": "Neutral Front",
      "visible_side": "Front of face, head level",
      "master": "masters/front.png",
      "native_source": "originals/front.png",
      "pixel_spec": "front-pixels",
      "origin": "photograph",
      "evidence": "observed",
      "references": ["capture-a"]
    }
  }
}
```

- Photo status is `usable`, `detail-only` or `retake`. Record the assessed view codes in `shows`. A detail-only photo can support a suitable detail. Keep the notes for a rejected photo even if the capture cannot be decoded. A retake cannot serve as visual evidence, and its pixels are not an input to the proof. For captures, verify anatomical sides on the exact native file. Another verified picture cannot supply its orientation. A useful one-angle image cannot document another direction.
- Extra views outside the catalog use an agreed `extra-` code, English title, `kind` of `angle`, `detail` or `state`, and `side_basis` of `subject`, `image` or `none`. Use a title such as “Near Front” if that is what the capture shows. For an image-relative label, say “Image Left” or “Image Right” in the title. It cannot satisfy an anatomical-side catalog minimum.
- Origins are `photograph`, `video-frame`, `render`, `generated`, or `artwork`. Use `observed` for direct captures, `documented` for material grounded in a matching reference, and `approved-estimate` only for an explicitly approved illustrative reconstruction in a separate concept-preview job. Each estimate links its `decision` to an `approved-proposal` specification. A generated image must never be labeled a direct capture.
- Masters and working native sources must be orientation-normalized single-frame PNG or JPEG files within the job. Convert other originals to working captures at native resolution. For photographic crops, `native_source` is the assessed capture, and `native_crop` is optional `[x, y, width, height]` in its native pixels. For a separately grounded render, preserve both its native render and the assessed photographic anchors. Omission or null `content_box` never authorizes upscaling. The verifier records the original file SHA-256, and compares decoded RGB hashes at equal dimensions to catch identical images even after lossless recompression. An empty gray panel cannot stand in for a missing view. Inspect near-duplicates and previously enlarged content visually.

### New designs and technical evidence

A text-only original design may have empty `photo_checks`. Record a private source ID for the design brief or canonical model. For each newly designed view set `origin` to `render`, `generated` or `artwork`, `evidence` to `approved-design`, and `decision` to the applicable specification. It must contain the actual design value, reply and the `covers` array of view codes explicitly covered by that decision. A general color approval cannot authorize hidden geometry. Nonhuman illustrative estimates likewise need a specific approved proposal with `covers`. All likeness-based views still require usable photographs of that person.

For an existing item, a local matched model, drawing or art sheet can establish actual geometry. In `technical_checks`, map a registered source ID to its job-relative `file`, `kind` (`model`, `drawing` or `artwork`), `revision`, `coverage_note`, boolean `sides_verified` and list `shows`. Inspect the actual source and limit the list to its evidenced views. Reference this ID in the view. A rendering from a verified model uses `documented`, not `observed`. The source bytes bind the proof. A self-contained source is preferable. Package externally linked drawing/model dependencies into one self-contained input or register and bind all material dependencies individually. Keep the original unmodified. For source photographs retain the matched native capture/crop. For design renders retain the native render, actual design decision and any model/artwork used.

## Version-bound release and contents

The pending review contains per-view `master` and `board` records. For each pass record `status: pass` only after completing its named observations. A failed view blocks release. Both owner decisions start pending. Only after explicit proof approval copy the current snapshot to `owner.snapshot`, set `owner.approval_status` to `approved` and retain `owner.approval_reply`. Only on an explicit delivery request set `owner.delivery_status` to `requested` and retain `owner.delivery_reply`. Record the owner's real words. A single reply must clearly request both actions to fill both fields.

Offer short, unambiguous choices in the owner's language. Supported English examples include “I approve this proof”, “Send the final ZIP”, and “Approved, send the final ZIP”. Persian equivalents are accepted. If two separate yes/no questions receive the same short affirmation, record distinct actual message IDs in `approval_event` and `delivery_event`. A bare yes used twice without context is insufficient. If a reply is unclear or unsupported, ask one short confirmation with explicit choices. Never extrapolate, translate a refusal into consent, or generate an owner's reply for a real job. Verify the record against the conversation even if the script accepts it.

The plan, assessed photos, native sources, masters and composed board bind the proof to one version. A change requires a fresh proof and current review. Existing ZIP names are never overwritten. For revisions assign a new version.

One ZIP contains a standalone English sheet in `sheet/`, the unchanged independent masters in `views/`, and `manifest.json`. Each view has a stable code, an English caption and an exact file mapping. The current landscape sheet embeds its filename map, overview and credits in metadata. Native pixels and evidence can be shown at section level when shared. Each SVG panel retains the full filename, actual title, pixels and evidence in its accessible title. Individual names follow `subject__variant__view-code__version.ext`. An approved estimate adds `-estimate` to its filename code. The manifest maps codes to files and checksums, records applicable appearance decisions and the English level, and excludes private replies. Inspect image metadata before proofing because the submitted master bytes are preserved. Perform the [final extraction check](review.md#owner-approval-and-extraction) before handing over the ZIP.

## Existing jobs

Use `python scripts/pack_sheet.py recheck-archive PLAN REVIEW` to compare a retained pre-0.2 human proof and its inputs with the original snapshot, including current independent image checks. The command reads the sibling SVG and never issues release approval. Keep the original plan, prompt files, inputs and proof intact. To revise a job, use a separate working copy, register the actual level choice and relevant source regions, resolve all applicable details, derive grouped values from the records and prepare a fresh proof. Do not rewrite an old submitted prompt to match a new template. Use the current prompt for fresh renders and obtain a new review and approval.
