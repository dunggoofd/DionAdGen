---
tags: [project, ad-generator]
---

# Static Ad Generator

AI-powered static ad generation using Nano Banana 2 via FAL API.

## How It Works

Three phases per brand:
1. **Phase 1** — Research brand and produce a Brand DNA doc
2. **Phase 2** — Fill 40 ad templates with brand-specific prompts
3. **Phase 3** — Run the generation script against FAL API

Full instructions → [[skills/references/phase-prompts]]

## Brands

| Brand | Product | Status |
|-------|---------|--------|
| [[brands/venom/brand-dna\|Venom Scents]] | 10ml Pheromone Roll-On | Active |
| [[brands/luxecore/brand-dna\|LuxeCore]] | Insulated Tote Bag | Active |

## Reference Files

- [[skills/references/phase-prompts]] — All 3 phase prompts
- [[skills/references/template-prompts]] — 40 ad templates with placeholders
- [[skills/SKILL]] — Claude Code skill definition (triggers + full tool brain)

## Running the Script

```bash
cd brands/{brand-name}
python generate_ads.py --templates 1,7,13
```

Requires `FAL_KEY` in environment. See [[skills/references/phase-prompts#Phase 3: Image Generation]].
