# Human coverage levels

Show the [visual comparison](../assets/human-levels.svg) at intake. Ask for the subject type and profile first, then offer the three levels. Record the user's choice. The level changes the shot list. The visual quality and release standard are identical.

For Persian intake, give the owner's paired labels in the user's language: “Basic and Essential”, “Standard and Complete”, and “Comprehensive and Advanced”, each beside its English identifier. The English identifiers on the sheet remain Essential, Standard and Master. If the person says only “complete” and the intended tier is unclear, ask “Standard or Master?”.

| Profile | Essential | Standard | Master |
|---|---|---|---|
| Portrait | **3.** Neutral Front, Left Front Three-Quarter, Left Profile. | **5 total.** Add Right Front Three-Quarter and Right Profile. | **10 total.** Add Back of Head, both Rear Three-Quarters, Eye Region Detail, and Nose and Mouth Detail. |
| Full Body | **4.** Standing Front, Standing Left Profile, Standing Back, Face Front. | **7 total.** Add Standing Right Profile and both Standing Front Three-Quarters. | **13 total.** Add both Standing Rear Three-Quarters, Face Left Profile, Face Right Profile, Hands at Rest Detail and Feet at Rest Detail. |
| Human Performance and Wardrobe | **7 core.** Standing Front, Standing Left Profile, Standing Back, Face Front, Happy Expression, Relaxed Weight Shift and Open Hand. **1 conditional.** Upper Garment Fabric. | **16 core total.** Add Standing Right Profile, both Standing Front Three-Quarters, Angry, Sad, Surprised, Face Left Front Three-Quarter, Action-ready Stance and Pointing Hand. **3 conditional total.** Add Hair or Head Covering Detail and Lower Garment Fabric. | **23 core total.** Add both Standing Rear Three-Quarters, Face Left Profile, Face Right Profile, Agreed Character Pose, Gripping Hand and Agreed Expressive Gesture. **5 conditional total.** Add Garment Fit and Footwear Detail. |

With every tier slot present and no additional features, the performance totals are 8, 19 and 28. After inspecting the first pictures, use the [appearance review](appearance-details.md) to name each conditional detail, combine it when one master demonstrably covers both regions, or document its inapplicability. Distinctive nails, worn items and garment layers may add views at any level. Show the final subject-specific count to the owner.

For a turnaround with acting and wardrobe continuity, show the [three-level shot map](../assets/performance-levels.svg). The [shared human catalog](human-views.csv) supplies the neutral anchors and turns. The [performance catalog](human-performance.csv) adds acting and wardrobe states. Within the performance profile a row marked `performance_use=on-request` is available for a specific brief. The separate Full Body profile retains its own angular and detail minimums. Face Front supplies the neutral comparator for four broad expressions. Add an agreed wearable such as `wearable:glasses` when needed. A different outfit or look has its own wardrobe variant and review.

The [view catalog](human-views.csv) lists every exact English **code**, **title**, kind, profile and first included level. The packager reads this same catalog. Standard includes every Essential view, and Master includes every Standard view. Each detail or state is a separate file. Counts exclude the board, manifest and purpose-specific additions. A request for both complete profile lists comprises two agreed scopes. The Full Body list alone contains its specified face anchors.

### Expression Sheet and Pose Sheet

| Performance section | Essential | Standard | Master |
|---|---|---|---|
| Expression Sheet | Neutral reference plus Happy | Add Angry, Sad and Surprised | Keep the five distinct states |
| Pose Sheet | Relaxed Weight Shift | Add Action-ready Stance | Add one explicitly agreed character pose |
| Hand Gestures | Open Hand | Add Pointing Hand | Add Gripping Hand and one explicitly agreed expressive gesture |

Place the shared neutral Face Front first in the performance Expression Sheet and count it once. The head section adds close angles and anatomical details as the tier expands. A portrait or body turnaround retains neutral geometry by default. Include separately selected acting or seated views only when needed. Every tier includes the appearance and wardrobe record, the specifications table and an equally rigorous review.

### Specialist views

| Add on request | When the extra frame changes a production decision |
|---|---|
| Slight Smile, Eye Squint, Lips Pressed, Brows Drawn Together, Inner Brows Raised, One Eyebrow Raised, One Mouth Corner Raised, Lips Slightly Parted | Facial rigging, asymmetric facial acting or a specified dialogue beat. The general continuity sheet already has five broad comparison states at Master. |
| Determined Expression | A named acting beat needs its own reference. Its relaxed mouth and concentrated brow can otherwise resemble Neutral or Angry. |
| Visible Ear Detail, Jawline and Neck | Ear geometry, a prosthetic, a jewelry contact, or beard design needs detail beyond the three-quarter head and true profiles. |
| Hands at Rest Detail, Feet at Rest Detail | Nail work, a resting hand asymmetry, paired footwear or stance contact needs its own native close-up. General pose and footwear continuity are covered elsewhere. |
| Garment Seam Detail | Construction, stitching or tailoring is part of the brief. The fitted silhouette and upper/lower surface views handle basic wardrobe continuity. |

Retain a requested specialist state and its own evidence even when another image looks similar. The full 42-view study remains available. Use [archive verification](delivery.md#existing-jobs) for historical human proofs and the current checks for a new production run.

From the skill folder, print the actual cumulative codes and titles for the selected brief:

```text
python scripts/pack_sheet.py list-views portrait Standard
python scripts/pack_sheet.py list-views full-body Master --activity grip
python scripts/pack_sheet.py list-views performance Master
python scripts/pack_sheet.py list-views performance Standard --show-roles --activity nails:left-hand --activity wearable:left-ear-hoop
python scripts/pack_sheet.py list-views performance Master --include-optional
```

Ask which extra poses the job needs. Each selected activity adds its named view at any level: `smile`, `speaking`, `seated` or `grip`. Agree the seated side, hand, prop and contact where relevant. A catalog view from a higher tier can be requested as an extra without renaming it. Use an `extra-` code for an agreed view outside the catalog. For genuine gaps use the [missing-view procedure](routes.md#missing-views).
