#!/usr/bin/env python3
"""Create display WebP files and compressed PNG social images.

Usage:
  python3 scripts/convert-thumbnails.py <slug> [<slug> ...]
  python3 scripts/convert-thumbnails.py --all

Requires Pillow with WebP support.
Input:  public/thumbnails/<slug>.png
Output: public/thumbnails/<slug>.webp (display)
        public/thumbnails/<slug>.png  (Open Graph / Twitter / JSON-LD)
"""

import argparse
import io
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor

from PIL import Image

DIR = Path(__file__).resolve().parent.parent / "public" / "thumbnails"


def process(slug: str) -> tuple[str, int, int, int]:
    src = DIR / f"{slug}.png"
    dst = DIR / f"{slug}.webp"
    original_size = src.stat().st_size

    with Image.open(src) as opened:
        im = opened.copy()
        icc = opened.info.get("icc_profile")

    if im.mode in ("RGBA", "LA") or "transparency" in im.info:
        rgba = im.convert("RGBA")
        im = rgba.convert("RGB") if rgba.getchannel("A").getextrema() == (255, 255) else rgba
    else:
        im = im.convert("RGB")

    # Only downscale unusually large source images; never upscale.
    if im.width > 1440:
        height = round(im.height * 1200 / im.width)
        im = im.resize((1200, height), Image.Resampling.LANCZOS)
        resized = True
    else:
        resized = False

    extra = {"icc_profile": icc} if icc else {}
    webp = io.BytesIO()
    im.save(webp, "WEBP", quality=82, method=6, **extra)
    dst.write_bytes(webp.getvalue())

    # Palette PNG remains compatible with KakaoTalk and other link crawlers.
    png = io.BytesIO()
    quantized = im.quantize(
        colors=256,
        method=Image.Quantize.FASTOCTREE if im.mode == "RGBA" else Image.Quantize.MEDIANCUT,
        dither=Image.Dither.FLOYDSTEINBERG,
    )
    quantized.save(png, "PNG", optimize=True, **extra)
    if resized or len(png.getvalue()) < original_size:
        src.write_bytes(png.getvalue())

    return slug, original_size, src.stat().st_size, dst.stat().st_size


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("slugs", nargs="*")
    parser.add_argument("--all", action="store_true", help="process every PNG thumbnail")
    args = parser.parse_args()
    if args.all == bool(args.slugs):
        parser.error("specify one or more slugs, or --all")
    slugs = sorted(p.stem for p in DIR.glob("*.png")) if args.all else args.slugs
    for slug in slugs:
        if Path(slug).name != slug:
            parser.error(f"invalid slug: {slug}")
        if not (DIR / f"{slug}.png").is_file():
            parser.error(f"missing file: {DIR / (slug + '.png')}")

    with ProcessPoolExecutor() as pool:
        results = list(pool.map(process, slugs))
    before = sum(r[1] for r in results)
    png = sum(r[2] for r in results)
    webp = sum(r[3] for r in results)
    print(f"{len(results)} files: before PNG={before:,} bytes; after PNG={png:,} bytes; WebP={webp:,} bytes; combined={png + webp:,} bytes")


if __name__ == "__main__":
    main()
