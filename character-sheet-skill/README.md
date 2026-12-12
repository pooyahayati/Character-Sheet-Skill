# Character Sheet Skill

This folder is the portable agent skill. Open [SKILL.md](SKILL.md) as the entry point, or place the complete folder in your personal Codex skills directory. Ask in your own language for a sheet of one identified subject. The agent will ask for the purpose, profile and coverage level before requesting photographs.

For example, ask: **“Create a reference sheet for my chair. Show me the three furniture levels, then list the photos you need.”** The agent should confirm the chair model and state, identify the front and request specific views. The first result is a capture plan. You review the English landscape proof before asking for the final package.

## Plan, review and deliver

The default proof uses the current landscape layout. Give the agent a separate level choice for each subject. If you request a correction, identify the affected view code. Approve the revised proof and ask for its ZIP when ready. Older plans follow the [existing job guidance](references/delivery.md#existing-jobs).

- [Human coverage levels](references/levels.md) and [identity and wardrobe](references/routes.md)
- [Avatars](references/avatar.md), [individual objects](references/object.md), [commercial products](references/product.md) and [jewelry](references/jewelry.md)
- [Specifications and studio presentation](references/presentation.md)
- [Two visual inspections and revision review](references/review.md)
- [Prepare a proof and verify the final ZIP](references/delivery.md)

With Python 3.10+ and Pillow installed, run the following command from this folder to see the three essential ring views:

```sh
python scripts/pack_sheet.py list-views set-ring Essential
```

The [illustrated project guide](https://github.com/pooyahayati/Character-Sheet-Skill#readme) includes the human example, route comparisons and credited photographic studies. The skill and software use the [MIT License](https://github.com/pooyahayati/Character-Sheet-Skill/blob/main/LICENSE).

[Pooya Hayati](https://pooyahayati.com)
