---
tags: [reference, process]
related: "[[Static Ad Generator]]"
---

# Static Ad Generator — Phase Prompts

---

## Phase 1: Brand Research

**Role:** Act as a Senior Brand Strategist conducting a full reverse-engineering of the target brand's visual and verbal identity.

**Objective:** Create a comprehensive Brand DNA document that will be used to write highly specific AI image generation prompts. Every detail matters because the output will be fed into an image model that needs exact specifications.

### Research Steps

1. **External Research** (use web search for each):
   - Design credits: Search for "who designed [Brand] branding", "[Brand] design agency case study", "[Brand] rebrand"
   - Public brand assets: Search for "[Brand] brand guidelines pdf", "[Brand] press kit", "[Brand] media kit", "[Brand] style guide"
   - Typography: Search for "[Brand] font", "[Brand] typeface", "what font does [Brand] use"
   - Colors: Search for "[Brand] brand colors", "[Brand] hex codes", "[Brand] color palette"
   - Packaging: Search for "[Brand] packaging design", "[Brand] unboxing", "[Brand] product photography"
   - Advertising: Search "[Brand] Meta Ad Library" for current ad creative styles
   - Press and positioning: Search for "[Brand] brand story", "[Brand] founding story", "[Brand] mission"

2. **On-Site Analysis** (fetch and analyze the brand URL):
   - Voice and Tone: Read hero copy, About page, and product descriptions. Give 5 distinct adjectives.
   - Photography Style: Describe lighting, color grading, composition, and subject matter.
   - Typography on site: Headline weight, body weight, letter-spacing, distinctive treatments.
   - Color application: Primary vs accent usage. Background colors. CTA color.
   - Layout density: Airy or dense? Grid-based or organic?
   - Packaging details: Physical appearance (materials, colors, shape, label placement, textures, translucency, matte vs gloss).

3. **Competitive Context:**
   - Search for 2–3 direct competitors and note visual differentiation.

### Output Format

Save as `brands/{brand-name}/brand-dna.md` with the following structure:

```
# [Brand Name] Brand DNA

## Brand Overview
Name / Tagline / Design Agency / Voice Adjectives [5] / Positioning / Competitive Differentiation

## Visual Identity
### Color Palette
Primary / Secondary / Accent / Background / CTA — include hex codes

### Typography
Headings font / Body font / Weight and spacing notes

### Design Aesthetic
Layout density, corner radius, overall visual language

## Product: [Specific Product Name]
### Features & Details
### Price & Variants

## Target Audience
Demographics / Psychographics / Lifestyle signals

## Brand Voice & Tone
5 adjectives + description of how they manifest in copy

## Key Messaging & USPs
Numbered list of core differentiators

## Photography & Imagery Style
Backgrounds / Lighting / Models / Settings / Mood

## Ad Style & Content Approach
Typical formats / Text overlay style / UGC usage / Offer presentation

## Image Generation Prompt Modifier
[Single 50-75 word paragraph to prepend to any image prompt. Include exact colors, font descriptions, photography direction, and mood.]
```

---

## Phase 2: Prompt Generation

**Task:** Take the 40 template prompts from `skills/references/template-prompts.md` and fill them in with brand-specific details that align with the Brand DNA document.

### Instructions

For each of the 40 templates:

1. Replace all `[BRACKETED PLACEHOLDERS]` with brand-specific details from the Brand DNA
2. Prepend the **Image Generation Prompt Modifier** from the Brand DNA as the first paragraph of every prompt
3. Set the correct `aspect_ratio` based on the template (most are `1:1`, `4:5`, or `9:16`)
4. Set `needs_product_images`:
   - `true` — template describes the actual product packaging appearing in the shot
   - `false` — template is pure lifestyle/UGC/editorial with no product shown (templates 8, 20, 29, 33, 39)
5. Keep all photography/composition/technical directions intact (lens, f-stop, lighting, framing)
6. Make copy feel authentic and specific to the brand and product

### Output Format

Save as `brands/{brand-name}/prompts.json`:

```json
{
  "brand": "Brand Name",
  "product": "Specific Product Name",
  "generated_at": "YYYY-MM-DD",
  "prompts": [
    {
      "template_number": 1,
      "template_name": "Headline",
      "prompt": "[Image Generation Prompt Modifier]. [Filled template prompt with all placeholders replaced]",
      "aspect_ratio": "4:5",
      "needs_product_images": true,
      "notes": ""
    }
  ]
}
```

---

## Phase 3: Image Generation

**Task:** Run the Python generation script to fire prompts to Nano Banana 2 via the FAL API.

### How to Execute

```bash
cd brands/{brand-name}
python generate_ads.py

# Or generate specific templates only:
python generate_ads.py --templates 1,7,13,15
```

### Script Behavior

`generate_ads.py` (copy from `brands/venom/generate_ads.py` or `skills/references/generate_ads.py`):

1. Reads `prompts.json` from the brand folder
2. Scans `product-images/` for available reference images
3. Uploads product images to FAL storage once (reused across templates)
4. For each prompt:
   - `needs_product_images: true` → calls `fal-ai/nano-banana-2/edit` with `image_urls`
   - `needs_product_images: false` → calls `fal-ai/nano-banana-2` (text-to-image)
5. Saves output images to `outputs/{nn}-{template-name}/`
6. Saves prompt text alongside each image as `prompt.txt`
7. Generates `index.html` gallery

### FAL API Details

**Text-to-Image:** `fal-ai/nano-banana-2`
- Input: `prompt`, `aspect_ratio`, `num_images`, `output_format`, `resolution`
- Aspect ratios: `auto`, `21:9`, `16:9`, `3:2`, `4:3`, `5:4`, `1:1`, `4:5`, `3:4`, `2:3`, `9:16`
- Resolution: `0.5K`, `1K`, `2K`, `4K` (default: `1K`)

**Edit / Image-Reference:** `fal-ai/nano-banana-2/edit`
- Same inputs as above + `image_urls` (array of URLs, up to 14)
- Product images must be uploaded to FAL storage first

### Prerequisites

```bash
pip install fal-client requests
export FAL_KEY="your-key-here"
```

### Folder Structure After Phase 3

```
brands/{brand-name}/
├── product-images/          # Product reference images
├── brand-dna.md             # Phase 1 output
├── prompts.json             # Phase 2 output
├── generate_ads.py          # Generation script
├── index.html               # Gallery of all generated ads
└── outputs/
    ├── 01-headline/
    │   ├── headline_v1.png
    │   └── prompt.txt
    ├── 04-features-benefits-point-out/
    └── ...
```
