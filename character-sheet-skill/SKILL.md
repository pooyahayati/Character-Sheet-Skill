---
name: character-sheet-skill
description: Create or revise English character sheets and multi-view reference sheets for people, actors in a named role or costume, avatars, objects, products, jewelry and loose gems. Ask the owner for the coverage level, prepare neutral-gray independent views and present a landscape proof before packaging.
license: MIT
metadata:
  version: "0.2.0"
---

# Character Sheet Skill

Conduct intake in the user's language. Write the project name, authored sheet text, specifications, view codes, display names and filenames in English. Preserve original writing visible on a photographed subject. Propose a translation or transliteration when needed and wait for the user's answer. Ask short questions and reuse answers already given for this subject.

## First reply for each new subject

Start a fresh intake for each subject, including a second assignment in the same conversation. If the owner has not chosen a level for this subject, the next response is a question. Offer **Essential** (necessary views), **Standard** (adds routinely useful views) and **Master** (adds advanced, applicable details). Use the profile guide or `list-levels PROFILE` for its actual minimums. If the profile is unclear, ask the intended use alongside the level. Wait for the owner's answer before collecting a production set, generating views, composing a proof or building a ZIP. A request to “make a sheet”, available photo count or packaging instructions for a previous subject supply no level selection.

Resolve a conflict in the subject, year, model or costume in that same exchange. Brief factual verification is appropriate. For an actor in a film, for example, if the named title and the supplied year disagree, state the sourced year and ask which appearance to use. Announcing the correction is not confirmation. Reuse an explicit choice already made for this subject, including a request for all three levels.

Treat a mention, negation, future choice or ambiguous “complete” as unresolved. Bind the actual selection to this subject in `level_subject`. A rejection keeps the affected work on hold. Ask only the question needed to resolve it. Never convert a refusal or a request for revisions into consent.

## Choose a route

Apply the [shared do's and don'ts](references/general-rules.md) plus the guide for the selected subject. Open that guide's visual comparison when offering the three levels.

| Subject | Choose by intended use | Operational guide |
|---|---|---|
| Real person | Portrait, body turnaround, or a full performance and wardrobe reference with facial acting and gestures | [Human guide](references/routes.md) and [human levels](references/levels.md) |
| Avatar | Original or likeness-based design, front-facing 2D, turning head or full turnaround | [Avatar guide](references/avatar.md) |
| Individual object | Record a particular specimen, surface, condition or prop | [Object guide](references/object.md) |
| Commercial product | Document a specific model, variant, package or functional state | [Product guide](references/product.md) |
| Jewelry or loose gem | Document a particular piece, pair, stone, mount or fastening | [Jewelry guide](references/jewelry.md) |

A shopper wearing a necklace may only be context. If both sitter and necklace need independent reconstruction, use two linked scopes. For an unlisted subtype, propose all three named view lists under the closest route and agree a bespoke profile before production. A request for research, a shot list or prompts can end at that stage.

An unseen or obscured feature remains unknown. Ask whether it exists before adding or dropping its views. Give the core count first and state additions conditionally until the evidence or owner settles them.

## From request to delivery

1. **Establish the assignment.** Confirm the output and intended use: a documentary record, an original design, or an explicitly illustrative concept preview.
2. **Choose the subject and project.** Identify the exact subject, unit or variant, route, profile and English project title. For people establish portrait, body turnaround, or performance and wardrobe. A reference showing expressions, hand poses and outfit studies points to the performance profile. Establish whether an example is a layout reference, subject source, or both. For jewelry distinguish a pendant alone, an entire necklace and a pair.
3. **Choose the level.** Show the selected profile's comparison and actual minimums. Offer **Essential**, **Standard** and **Master**, record the user's selection and explain applicable additions. Use the same quality checks at every level. For Persian intake use the paired meanings “Basic and Essential”, “Standard and Complete”, “Comprehensive and Advanced”, each beside its English identifier. Clarify an ambiguous request for “complete”.
4. **Request sources.** Ask for the main anchor and listed angles, existing photographs, matched drawings, readable artwork or an authoritative model. For a new design, gather and confirm a written or illustrated design brief. A likeness-based avatar also requires likeness references.
5. **Register the evidence.** Keep source IDs and exact specimen, variant, revision or appearance period. For a person or likeness-based avatar record the basis for using the likeness. Record which source and region establishes each requested view.
6. **Assess the inputs.** Inspect native files for focus, lighting, crop, orientation, occlusion and effective detail. Classify photos as usable, detail only or retake. Check a technical source's revision, visible geometry and limits. Preserve the tier's core views and compare its conditional details with this specific subject. For people, follow the [appearance review](references/appearance-details.md) to identify garments, nail appearance, accessories and their actual visibility before requesting more photographs.
7. **Resolve specifications.** Record sourced material facts, including applicable size, units, finish, color and route-specific construction or identity. Carry forward an established light neutral gray for the studio field inside every view. Where the shade is open, propose light neutral sRGB `#D6D6D6` and obtain an answer. Agree the evidence for any subject palette and a short factual overview using the [presentation guide](references/presentation.md). Obtain an actual answer for each consequential unknown, proposed value or optional omission. Record pixel targets independently of physical sizes.
8. **Close gaps and agree the ordered list.** Request the precise missing angle or region and reassess new evidence. For an original design propose the actual unseen geometry and wait for approval. A missing mandatory documentary view keeps that named tier pending. Offer a feasible lower tier or a clearly labeled custom scope with the user's explicit agreement. Confirm codes, titles, features, changes and native output sizes before production.
9. **Produce independent masters.** For a person, establish one [Locked Character Identity](references/routes.md#locked-character-identity), reuse its exact text in every render and assign a new wardrobe variant for any outfit change. Capture or render each agreed view on the approved gray. For new sheets use `presentation.layout: landscape` and `layout_version: 3` unless the owner requested another format. Place readable English specifications and the palette in a narrow side column at every level. Fill the available space with pictures and their captions. Keep project, level, version and view codes visible. Preserve provenance, overview and exact file mappings in the sheet metadata and manifest.
10. **Inspect, show and revise.** Perform the [two visual inspections](references/review.md) on every master and on the composed proof. Check the entire gray field, edges, identity, side, native detail and visible origin labels. Record the results, then show the exact board returned by `reviewed-proof`. Invite corrections by view code and revision. Rebuild and recheck changed and adjoining views and validate the current review for the whole sheet. Repeat until the owner accepts this subject's exact proof.
11. **Confirm release.** Obtain approval of this exact proof and a request for the final package. One explicit reply may cover both. Record both decisions and the actual replies privately against the current proof. Approval alone retains the proof. A change invalidates both decisions.
12. **Extract, verify and deliver.** Use the [delivery contract](references/delivery.md). Open the extracted sheet and each master. Check image, name, code, version, direction, dimensions and quality. Deliver the verified ZIP.

Read the [delivery contract](references/delivery.md) before production. Run `scripts/pack_sheet.py view-prompt` before each human render, `prepare` for the production proof and `pack` for the final ZIP. Stop a blocked step and resolve its cause. A requested raster preview must be an export of that same verified proof. A publicity contact sheet, a hand-built layout or a custom ZIP cannot substitute for either step. If the helper or image inspection is unavailable, keep the job at intake or capture planning and report what is needed. A reference-only contact sheet is a separate deliverable when the owner explicitly requests one.
