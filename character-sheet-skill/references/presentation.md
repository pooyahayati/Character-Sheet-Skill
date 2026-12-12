# Sheet and independent image presentation

## Agree on a visual brief

Ask what the supplied examples demonstrate. Use the approved section hierarchy, framing and relative scale as layout references. Only use a depicted person or item as the new subject when the user designates it as such. Keep examples of different people, items and outfits out of the identity/source register.

Show an appropriate neutral gray against one representative silhouette. Light neutral sRGB `#D6D6D6` is a proposal for a dark or mixed subject. Medium neutral `#A8A8A8` is a proposal for a very pale subject or a light reflective edge. If neither separates the silhouette, propose another neutral gray. Obtain the actual choice, keep it consistent across the set, and record it independently of the subject's material or colors. Use the project gray inside each standalone file as well as behind every sheet panel. Use a quiet light-gray sheet page, legible dark type and thin separators.

Reuse the owner's established gray when it applies. If a studio target darker than the medium option is explicitly requested, record the named hex in the actual `presentation.reply` or retain the owner's answer to that specific darker proposal in `presentation.alternate_gray_reply`. A dark field in a source photograph provides no approval for changing the studio gray.

For new renders set the environment or composite the approved matte before export. For photographs use a neutral capture or a permissioned, faithful matte. Inspect flyaway hair, glasses, lace, open links, prongs, internal holes, shadows and pale edges at original scale. Preserve fine structure and any observed subject colors. If a matte would damage evidence, ask for a gray-background recapture. A sheet border cannot correct a colored environmental backdrop in a standalone subject view.

Convert working exports to sRGB with color management before sampling the gray or subject chips. Retain the original capture and its embedded profile. The packager rejects incompatible ICC profiles or conflicting untagged transfer curves. An untagged delivery file must already be known to be encoded in sRGB. Assigning an sRGB tag to unchanged linear RGB, Display P3 or CMYK values changes the visible result.

For native artwork, a scan of a flat work, or a macro entirely filled by the subject, preserve the original pixels at 1:1 on a gray surround. Agree the total output pixels and native content pixels separately. Do not frame a whole scene on gray and call it a studio capture. An image with clear transparent background must be flattened on the agreed gray for the delivered master.

For a tight crop, mark three or more clean `background_points` away from the subject. Every supplied patch must pass. If a detail has only one visible strip of gray, distribute the points along it, including the middle. The verifier checks the strip against interior samples. Never invent empty areas by widening a crop. A colored scene visible between hair, limbs or fittings still needs correction even if several sampled points pass.

The verifier looks inside a gray frame across all routes. For a genuine rectangular nonhuman subject that fails this test, inspect all four edges against the source. Only if the rectangle is the subject itself, record `rectangular_subject` on that view with the exact master file's `sha256` and an `edge_observation` describing the verified boundary. Never use this for a framed scene. Changing the file invalidates the observation. This exception leaves outer gray checks and both inspections in force.

## Organize by production use

When the owner requests an exact background match, set `presentation.background_mode` to `matched` and record their instruction. Work on native-sized copies. Sample clean studio regions, preserve foreground color, fine hair, finger boundaries and real contact shadows, and check enclosed openings. Compare the original and corrected contours at 100%. The verifier checks separated clean patches and the field inside the frame. Matched samples must equal the approved sRGB triplet. The default `studio` mode allows normal tonal variation in photographed gray. Both modes also require visual inspection across the entire field.

| Route | Panel families | Visual checks |
|---|---|---|
| Human | Full Body Turnaround or Head Turnaround, Expression Sheet, Head Details, Pose Sheet, Hand Gestures, Wardrobe and Accessories. Add Micro-expressions for a brief requiring subtle facial actions. | Align feet and head height across turns. Use the same face crop, eye line and lighting for expressions. Keep gesture silhouettes and finger contacts legible. |
| Avatar | Turnaround, Face and Expressions, Pose and Movement, Attachments and Details | Maintain silhouette, pivots, design colors, line scale and rig vocabulary. Keep a fixed-body turn separate from an acting pose. |
| Object | Whole Object and Orientation, Surface and Construction, Condition and Marks | Keep the specimen, face orientation and distinguishing wear consistent. Give original artwork/texture usable native pixels. |
| Product | Product Views, Operating States and Contents, Construction and Controls, Markings and Graphics | Match the SKU, assembly state, connectors, seams, graphics and handed component positions. Name an open/closed state in its own file. |
| Jewelry | Piece and Orientation, Settings and Surface, Fastenings and Connections, Measurements when documented | Keep the face, back, post or bail, stone count and member of a pair identifiable. Preserve holes and fine edges against gray. |

Use named sections and a consistent reading order across the landscape page. Give complete bodies and primary geometry enough area to compare them. Use closer crops for expressions and small material details. Set the same visual scale within a turnaround and align a shared floor line where applicable. A head crop can be larger than its corresponding whole-body anchor. Use a single export per view code even if a neutral face also anchors the expression comparison.

During shot selection, name the decision each close-up supports. A new angle can reveal asymmetry or a hidden fastening. A second nearly identical pose may add little. Keep the agreed minimums and offer specialist frames when the stated use needs them. Preserve explicitly requested states and evidence-bearing details.

Place **Specifications** and **Color Palette** in a high-contrast column occupying about 26.8% of the inner width, one fifth narrower than the earlier landscape format. Wrap long values at a legible size. Reuse the released width and bottom space to enlarge complete photographs. Keep the lower edge free from production notes. Embed the overview, file map and credits with the sheet. Identify AI reconstruction visibly in the heading or the relevant panel. A palette may identify skin, hair, outfit and accessories for a person, or ground, materials and components for an item. Every subject swatch carries an English role, sRGB value and basis. Label a pixel sample as **image sample** and record its view and coordinates. A **specified color** requires an explicit design decision or a traceable specification. Record the studio gray separately.

## Acceptance at actual size

Open each independent file, inspect representative gray areas and the subject/background boundary, and compare it with its own source. Open the composition at desktop width and check headings, image sizes, swatches, visible codes and the specifications. At full size check exact filenames, credits in the export metadata and the frame boundaries at the lower edge. For human performance, compare neutral and expressive frames for identity, look direction, framing and visible movement. Recheck the extracted sheet and masters at delivery.
