import argparse
import json
import os
import re
import sys
from pathlib import Path

import fal_client
import requests

TEXT_TO_IMAGE_MODEL = "fal-ai/nano-banana-2"
EDIT_MODEL = "fal-ai/nano-banana-2/edit"


def upload_image(image_path: Path) -> str:
    return fal_client.upload_file(image_path)


def call_fal(model: str, payload: dict) -> dict:
    return fal_client.run(model, arguments=payload)


def download_image(url: str, dest: Path):
    response = requests.get(url)
    response.raise_for_status()
    dest.write_bytes(response.content)


def slugify(text: str) -> str:
    return re.sub(r"[^a-z0-9-]", "-", text.lower()).strip("-")


def generate_gallery(brand_folder: Path, results: list, gallery_file: str = "index.html"):
    items = []
    for r in results:
        num = r["template_number"]
        name = r["template_name"]
        prompt_preview = r.get("prompt", "")[:300].replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
        error = r.get("error")

        img_tags = ""
        for img_path in r.get("images", []):
            rel = img_path.relative_to(brand_folder)
            img_tags += f'<img src="{rel}" style="max-width:100%;border-radius:8px;margin:4px 0;">\n'

        status_badge = (
            '<span style="color:#c00;font-size:12px;">Failed</span>'
            if error
            else '<span style="color:#090;font-size:12px;">Done</span>'
        )

        items.append(f"""
<div style="border:1px solid #ddd;border-radius:12px;padding:16px;background:#fff;">
  <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:8px;">
    <h3 style="margin:0;font-size:14px;color:#333;">#{num} — {name}</h3>
    {status_badge}
  </div>
  {img_tags if img_tags else '<p style="color:#aaa;font-size:12px;">No image</p>'}
  <details style="margin-top:8px;">
    <summary style="font-size:12px;color:#888;cursor:pointer;">Prompt</summary>
    <p style="font-size:11px;color:#666;margin:8px 0 0;white-space:pre-wrap;">{prompt_preview}{"..." if len(r.get("prompt","")) > 300 else ""}</p>
  </details>
</div>""")

    html = f"""<!DOCTYPE html>
<html>
<head>
  <meta charset="utf-8">
  <title>Ad Gallery — {brand_folder.name}</title>
  <style>
    body {{ font-family: -apple-system, BlinkMacSystemFont, sans-serif; background:#f5f5f5; padding:24px; margin:0; }}
    h1 {{ font-size:22px; margin:0 0 20px; }}
    .grid {{ display:grid; grid-template-columns:repeat(auto-fill, minmax(280px, 1fr)); gap:16px; }}
  </style>
</head>
<body>
  <h1>Ad Gallery — {brand_folder.name}</h1>
  <div class="grid">{''.join(items)}</div>
</body>
</html>"""

    gallery_path = brand_folder / gallery_file
    gallery_path.write_text(html)
    print(f"Gallery saved to {gallery_path}")


def main():
    if not os.environ.get("FAL_KEY"):
        print("Error: FAL_KEY environment variable not set")
        sys.exit(1)

    parser = argparse.ArgumentParser(description="Generate ads via Nano Banana 2 / FAL API")
    parser.add_argument(
        "--templates",
        type=str,
        help="Comma-separated template numbers to generate (e.g. 1,7,13)",
    )
    parser.add_argument(
        "--templates-ev",
        type=str,
        dest="templates_ev",
        help="Comma-separated EV template numbers to generate from ev-prompts.json (e.g. 1,7,13)",
    )
    parser.add_argument(
        "--templates-ev-icp",
        type=str,
        dest="templates_ev_icp",
        help="Comma-separated EV ICP template numbers to generate from ev-icp-prompts.json (e.g. 1,7,13)",
    )
    parser.add_argument(
        "--templates-4wd",
        type=str,
        dest="templates_4wd",
        help="Comma-separated 4WD template numbers to generate from 4wd-prompts.json (e.g. 1,7,13)",
    )
    args = parser.parse_args()

    brand_folder = Path.cwd()

    fourwd_mode = args.templates_4wd is not None
    ev_icp_mode = args.templates_ev_icp is not None
    ev_mode = args.templates_ev is not None
    if fourwd_mode:
        prompts_file = brand_folder / "4wd-prompts.json"
        outputs_subdir = "outputs-4wd"
        gallery_file = "4wd-index.html"
    elif ev_icp_mode:
        prompts_file = brand_folder / "ev-icp-prompts.json"
        outputs_subdir = "outputs-ev-icp"
        gallery_file = "ev-icp-index.html"
    elif ev_mode:
        prompts_file = brand_folder / "ev-prompts.json"
        outputs_subdir = "outputs-ev"
        gallery_file = "ev-index.html"
    else:
        prompts_file = brand_folder / "prompts.json"
        outputs_subdir = "outputs"
        gallery_file = "index.html"

    if not prompts_file.exists():
        print(f"Error: {prompts_file.name} not found in {brand_folder}")
        sys.exit(1)

    with open(prompts_file) as f:
        data = json.load(f)

    prompts = data["prompts"]

    if fourwd_mode:
        template_arg = args.templates_4wd
        label = "4WD template(s)"
    elif ev_icp_mode:
        template_arg = args.templates_ev_icp
        label = "EV ICP template(s)"
    elif ev_mode:
        template_arg = args.templates_ev
        label = "EV template(s)"
    else:
        template_arg = args.templates
        label = "template(s)"

    if template_arg:
        requested = {int(t.strip()) for t in template_arg.split(",")}
        prompts = [p for p in prompts if p["template_number"] in requested]
        print(f"Generating {len(prompts)} {label}: {sorted(requested)}")
    else:
        print(f"Generating all {len(prompts)} {label}")

    total_prompts = len(prompts)

    # Scan for product images
    product_images_dir = brand_folder / "product-images"
    product_image_paths = []
    if product_images_dir.exists():
        for ext in ("*.png", "*.jpg", "*.jpeg", "*.webp"):
            product_image_paths.extend(sorted(product_images_dir.glob(ext)))

    print(f"Found {len(product_image_paths)} product image(s)")

    # Upload product images once
    product_image_urls = []
    if product_image_paths:
        print("Uploading product images to FAL storage...")
        for img_path in product_image_paths:
            print(f"  Uploading {img_path.name}...")
            url = upload_image(img_path)
            product_image_urls.append(url)
            print(f"  -> {url}")

    outputs_dir = brand_folder / outputs_subdir
    outputs_dir.mkdir(exist_ok=True)

    results = []

    for i, prompt_item in enumerate(prompts, 1):
        template_num = prompt_item["template_number"]
        template_name = prompt_item["template_name"]
        prompt_text = prompt_item["prompt"]
        aspect_ratio = prompt_item.get("aspect_ratio", "1:1")
        needs_images = prompt_item.get("needs_product_images", False)

        folder_name = f"{template_num:02d}-{slugify(template_name)}"
        output_dir = outputs_dir / folder_name
        output_dir.mkdir(exist_ok=True)

        print(f"\n[{i}/{total_prompts}] {template_name} ({aspect_ratio})")

        (output_dir / "prompt.txt").write_text(prompt_text)

        payload = {
            "prompt": prompt_text,
            "aspect_ratio": aspect_ratio,
            "num_images": 1,
            "output_format": "png",
            "resolution": "1K",
        }

        if needs_images and product_image_urls:
            model = EDIT_MODEL
            payload["image_urls"] = product_image_urls[:14]
        else:
            if needs_images and not product_image_urls:
                print("  Warning: needs_product_images=true but no product images found, using text-to-image")
            model = TEXT_TO_IMAGE_MODEL

        try:
            print(f"  Calling {model}...")
            result = call_fal(model, payload)

            images_data = result.get("images", [])
            saved_paths = []

            for j, img_data in enumerate(images_data):
                img_url = img_data["url"] if isinstance(img_data, dict) else img_data
                img_filename = f"{slugify(template_name)}_v{j + 1}.png"
                img_dest = output_dir / img_filename
                print(f"  Downloading -> {img_filename}")
                download_image(img_url, img_dest)
                saved_paths.append(img_dest)

            results.append({
                "template_number": template_num,
                "template_name": template_name,
                "prompt": prompt_text,
                "images": saved_paths,
            })

            print(f"  Done. {len(saved_paths)} image(s) saved.")

        except Exception as e:
            print(f"  Error: {e}")
            results.append({
                "template_number": template_num,
                "template_name": template_name,
                "prompt": prompt_text,
                "images": [],
                "error": str(e),
            })

    print("\nGenerating gallery...")
    generate_gallery(brand_folder, results, gallery_file)

    success = sum(1 for r in results if r.get("images"))
    print(f"\nDone. {success}/{len(results)} {label} generated successfully.")


if __name__ == "__main__":
    main()
