# Choose human details from the reference photographs

Start with the exact core views for the selected profile and level. Inspect the initial photographs at native size, including the back of each visible hand, neckline, ears, wrists, garment layers and feet. Record the source ID, visible region and which side it shows. Look at these features for every person. The sitter's gender alone establishes neither nail finish nor accessories. A reference for a different outfit or period belongs to its own variant.

| What the references establish | How to change the shot list and written specifications |
|---|---|
| Painted, patterned or otherwise distinctive nails | Record visible color in the photographed light, finish, length, shape and differences between hands or fingers where discernible. Include a named nail detail showing the backs of the fingers when the finish distinguishes the look or the brief requests it. Frame both hands together if every relevant nail resolves clearly. Use separate sides when patterns differ or scale requires it. |
| Natural-looking nails, pocketed hands, gloves or a color cast | Describe only visible appearance. A palm-only pose rarely shows the nail plates. If nail appearance matters and the fingers are hidden, ask for a clear back-of-hand photo in diffuse light or ask the owner what the look requires. Record an exact polish name or color code only from a confirmed specification or calibrated source. |
| Earrings, rings, watch, glasses or another visible accessory | Record the actual item, count, position, side and distinguishing visible features. Include a named close-up when an anchor cannot show the finish or construction at the needed size. For an asymmetric pair, cover both sides. A full jewelry construction sheet is a separate scope. |
| T-shirt, jacket, dress, uniform, head covering or a single continuous garment | Name the item in the caption and specifications, e.g. **T-shirt texture**, **Jacket weave**, **Dress bodice texture** or **Headscarf drape**. For a one-piece dress with one continuous fabric, one resolved texture can cover both garment regions after confirmation. Separate the regions or add a layer detail when they actually differ. |
| Bare feet or hidden footwear | A clear head-to-toe reference or an owner-confirmed barefoot design can establish that a footwear detail is inapplicable. A portrait cropped at the knee leaves footwear unresolved. Ask for the missing photo if the agreed use requires it. |

Use the supported core for a named tier. For each conditional detail choose a separate file, coverage in an agreed existing view, or documented inapplicability. Keep unknown details open if they affect the brief. If an applicable view cannot be obtained, use the [missing-view procedure](routes.md#missing-views). Show the owner the revised English captions and count before rendering. If polish, jewelry or clothing changes, record the affected look as a separate version and keep its evidence apart.

## Plan fields

In a new human job, record `appearance_details` for every applicable tier slot and every selected `nails`, `wearable` or `garment` feature. The five performance slots are listed in [human levels](levels.md). Select individual additions using `nails`, `nails:left-hand`, `wearable:left-ear-hoop` or `garment:outer-jacket` in `activities`. Choose the shortest unique code that identifies the item and side. Items outside this catalog may use an agreed `extra-` code.

| Action | Required record |
|---|---|
| `include` | Give the subject-specific English `title` and a descriptive `specification` key. Match the title in the view record, caption and manifest. Link an assessed `reference` and its visible `region`, or use the owner's actual `reply` or approved specification for an explicitly chosen design. |
| `covered` | Supply the title, specification and source as above, plus an agreed `covered_by` mapping. The named master must actually show the feature at the required scale. For a captured feature, its assessed source must list both codes. Compare both claims in the two visual passes. |
| `not-applicable` | For a conditional catalog slot, record a positive `reason` and an assessed reference with its region, or the owner's real answer. Leave that slot out of the selected files. A missing source for a relevant feature is still an open question. |

For example, if the photos show a plum manicure and one hoop on the left ear, the distinct view titles could be **Plum manicure** and **Left ear hoop**. Record nail appearance and the hoop in the specifications table and identity or wardrobe record. If the hands are out of frame, a suitable first question is “Could you send a photo showing the backs of your hands in this look?” Check again after receiving it. Apply the same reasoning to a person wearing a suit, a dress or a sleeveless top.
