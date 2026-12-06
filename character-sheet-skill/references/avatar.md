# Avatars reference sheets

Read the [shared do's and don'ts](general-rules.md) with this guide. Show the [three-level visual guide](../assets/avatar-levels.svg) for this route before requesting references.

## Intake and construction

Choose a single approved design revision. Ask whether this is an original design or a stylized likeness, which view directions will appear in production, and whether a turn, speech rig or separate accessory files are needed. A flat front-facing avatar, a turning head and a full turnaround have different minima. A non-speaking or faceless design that cannot meet a flat facial template can use another suitable profile or an explicitly bespoke list.

For an original design with no photo, a written brief is a valid starting point. Propose the actual geometry, attachment sides, proportions, palette, finish, hidden surfaces, pose and intended pixels that still need a decision. Ask short questions, such as “Should the back be plain teal?” Record the user's answer. Generate an anchor or prepare a drawing from the confirmed brief. Show it when the brief leaves a visual decision open. A single frontal approval establishes only what is visible or explicitly specified. For a likeness, add the [human likeness checks](routes.md) and source photographs. Keep stylization separate from claims about the real person.

| Do | Don't |
|---|---|
| Lock silhouette, relative lengths, palette, line or shading treatment, character-left and the neutral pose. | Move a one-sided antenna to keep it on the same side of each image. |
| Separate a head rotation from a body rotation. For 2D expressions keep the same framing, eye spacing and face outline. | Present a head turn, a blink or a crop as an independent full-body camera angle. |
| Establish the actual back, underside, joint attachments and occlusion order against a design decision or matching artwork. | Invent seams, hidden limbs, logos or fasteners from a front-only drawing. |
| Use the target rig's actual viseme IDs and agreed expressions. Give each identified attachment and shape its own code when required. | Impose a generic mouth chart, draw facial features absent from the design, or silently mirror an accessory. |
| Compare the master with the model/anchor at full size and with adjacent turns on the proof. | Label a generated design as a photograph or as a documented feature of the real person. |

**Missing view.** For an existing avatar, request its model, matching artwork or an authoritative design sheet of the same version. For an original avatar, name the unseen part, propose one concrete design, wait for that decision and render it as approved design. A documentary reconstruction of an existing asset stays pending without matching evidence.

**Prompt example.** Use the approved character anchor and the antenna decision. Render Left Profile at the agreed pixels. Preserve the attachment on the character's own left, limb count, body depth and matte palette. Keep the camera level and only show parts visible from that side. Reject swapped attachments, a new contour or a change of finish.

## Minimum individual views

Each column lists its **additions**. Counts are cumulative and exclude conditional features. The [view catalog](subject-views.csv) supplies the exact stable codes and English titles used by the packager.

| Profile | Essential | Standard adds | Master adds |
|---|---|---|---|
| **Front-facing 2D Avatar** `flat-avatar` | **2 total.** Neutral Front, Face Detail. | **4 total.** Eyes Closed Front, Smiling Front. | **8 total.** Speaking Front, Surprised Front, Eye Design Detail, Mouth Design Detail. |
| **Turning Avatar Head** `avatar-head` | **3 total.** Head Front, Head Left Three-Quarter, Head Left Profile. | **6 total.** Head Right Three-Quarter, Head Right Profile, Head Back. | **10 total.** Head Left Rear Three-Quarter, Head Right Rear Three-Quarter, Head Top, Facial Feature Detail. |
| **Full Turnaround Avatar** `turnaround-avatar` | **3 total.** Neutral Front, Left Profile, Neutral Back. | **6 total.** Right Profile, Left Front Three-Quarter, Right Front Three-Quarter. | **11 total.** Left Rear Three-Quarter, Right Rear Three-Quarter, Top, Underside, Defining Feature Detail. |

Select mounted components only when present and needed. Use one `mouth-shape:<rig-id>` per approved speech shape. Named repeated parts use options such as `accessory:visor`. The `seated` and `grip` options add the requested poses. Use the [delivery contract](delivery.md) for per-instance IDs, approved overlaps and missing evidence.
