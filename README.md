[![Landscape human performance sheet, with eight body angles, face and hand studies, wardrobe details and a specifications table](docs/images/human-performance-master.png)](docs/images/human-performance-master.png)

# Character Sheet Skill

Build an English multi-view reference sheet and individual, accurately named image files for one person, avatar, object, product or piece of jewelry. Use it when an illustrator, modeler, animator or photographer needs to see the same subject from several directions and understand which details the sources actually establish.

The image above is a 28-view **studio reconstruction** using Brad Pitt as the likeness reference. Open the image at full size to read the specifications. Its sections illustrate one human performance brief. A new job starts with its own subject, photographs, wardrobe and view list. Photographic likeness references are credited to NASA photographers Joel Kowsky and Aubrey Gemignani. [Image references and example gallery](docs/examples.md)

## First use

1. Download the [skill package](https://github.com/pooyahayati/Character-Sheet-Skill/releases) or open the [portable skill guide](character-sheet-skill/README.md). The folder containing `SKILL.md`, `references/`, `assets/` and `scripts/` is the complete skill. To install it in Codex, place that folder under your personal skills directory (usually `~/.codex/skills/`) and start a new chat. You can also give an agent the local `SKILL.md` path directly.
2. Try: **“Use Character Sheet Skill to plan a documentary sheet of my ring. Show me the three coverage levels and tell me which photos to send.”** The first result should be a choice of profiles and levels, followed by a list of the actual views and specific photo requests. You can conduct the conversation in your own language.
3. Supply the available references. Confirm the proposed English project title, any missing specifications, and the final shot list. You receive a landscape proof to inspect. Request changes by view code or approve that exact proof and ask for the final ZIP.

An agent needs image access to examine sources and finished views. Capture, rendering or image generation needs a suitable tool or supplied masters. The bundled Python helper prepares and packages existing masters. Its commands require Python 3.10+ and Pillow. From the repository root, try:

```sh
python -m pip install Pillow
python character-sheet-skill/scripts/pack_sheet.py list-profiles jewelry
python character-sheet-skill/scripts/pack_sheet.py list-views set-ring Essential
```

The last command prints the three individual views for a stone-set ring: Face Up, Setting Side Profile and Gallery Underside.

## Choose the subject and coverage

| Route | Typical decisions | Minimums, codes and visual guides |
|---|---|---|
| Real person | Appearance period, wardrobe, portrait, body turnaround or performance | [Human levels](character-sheet-skill/references/levels.md) · [Identity and capture](character-sheet-skill/references/routes.md) |
| Avatar | Flat artwork, a turning head or a full character with fixed proportions and attachments | [Avatar guide](character-sheet-skill/references/avatar.md) |
| Individual object | A particular specimen, front and reverse, condition and construction | [Object guide](character-sheet-skill/references/object.md) |
| Commercial product | Specific model, variant, operating state, assembly or packaging | [Product guide](character-sheet-skill/references/product.md) |
| Jewelry and gems | Loose stone, mounted setting, individual piece, fastening or pair | [Jewelry guide](character-sheet-skill/references/jewelry.md) |

**Essential** covers the core views. **Standard** adds the angles and details routinely needed for that profile. **Master** adds the complete applicable catalog for the agreed use. Native image quality and the two visual reviews apply at all three levels. A surface crop can establish texture. An unseen back, underside or fastening needs separate evidence or an explicit scope decision.

## What gets delivered

One ZIP contains a self-contained English sheet in `sheet/`, one native image for each agreed code in `views/`, and `manifest.json` with the file mapping, source classifications, pixel dimensions and checksums. The owner sees the exact proof before delivery. A different wardrobe, product variant or revised proof has its own identity or version as applicable.

The current workflow binds the level to one subject and records proof approval separately from the request for a ZIP. The default sheet is landscape. It identifies AI-generated views visibly, even when they follow documented references. Each image is checked for gray patches, native detail and duplicate pixels. A reviewer still needs to inspect the actual views, hair and edges, identity, pose, orientation and source accuracy.

When moving from 0.1.x, keep old proofs intact and follow the [existing job guidance](character-sheet-skill/references/delivery.md#existing-jobs). Historical approval never authorizes a changed proof.

## Documentation

- [Walk through a job, give feedback and reopen a route](docs/using-the-skill.md)
- [View example sheets and photographic coverage studies](docs/examples.md)
- [Choose human wardrobe, nails and accessory details from references](character-sheet-skill/references/appearance-details.md)
- [Compose the landscape sheet and check its gray background](character-sheet-skill/references/presentation.md)
- [Review individual masters and the complete sheet](character-sheet-skill/references/review.md)
- [Prepare a proof and build the verified package](character-sheet-skill/references/delivery.md)

To run the repository checks in an environment with Pillow installed:

```sh
python -B -m unittest discover -s tests
```

The [conversation trials](tests/behavioral-evals.md) exercise a separate boundary. They check what the agent asks and does before a production plan exists.

Maintainers can build the portable ZIP from a specific commit. The builder includes the skill directory and the repository license. The output directory must have room for a new file of that version.

```sh
python tools/build_release.py --ref HEAD --out dist
```

## License

The skill instructions and software use the [MIT License](LICENSE). Reference photographs and third-party media retain the rights listed with their examples.

## Author

[Pooya Hayati](https://pooyahayati.com)
