#!/usr/bin/env python3
"""Render the horizontal Caveat Brush watermark as a transparent PNG."""

import argparse
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont, ImageOps

from branding import WATERMARK

ASSETS = Path(__file__).resolve().parents[1] / "assets"
SCALE = 2


def watermark(text, font_path, size, opacity, shadow_alpha):
    font = ImageFont.truetype(str(font_path), size)
    left, top, right, bottom = font.getbbox(text)
    # Allow room for the Gaussian tail and its downward offset at working scale.
    width = right - left + 56
    height = bottom - top + 60
    alpha = Image.new("L", (width, height))
    ImageDraw.Draw(alpha).text((28 - left, 30 - top), text, font=font, fill=255)
    if alpha.getbbox() is None:
        raise ValueError("Text must contain visible glyphs")

    shadow = Image.new("L", alpha.size)
    shadow.paste(alpha, (0, 3))
    shadow = shadow.filter(ImageFilter.GaussianBlur(8))
    output_size = ((width + 1) // SCALE, (height + 1) // SCALE)
    ink = alpha.resize(output_size, Image.Resampling.LANCZOS)
    shadow = shadow.resize(output_size, Image.Resampling.LANCZOS)
    # Keep solid brush strokes pure white, with the ambient shadow around them.
    shadow = ImageChops.multiply(shadow, ImageOps.invert(ink))
    base = Image.new("RGBA", output_size)
    base.putalpha(shadow.point(lambda a: round(a * shadow_alpha / 255)))
    lettering = Image.new("RGBA", output_size, "white")
    lettering.putalpha(ink.point(lambda a: round(a * opacity)))
    return Image.alpha_composite(base, lettering)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--text", default=WATERMARK, help="Single line of lettering")
    parser.add_argument("--font", type=Path, default=ASSETS / "CaveatBrush-Regular.ttf",
                        help="TrueType font (default: bundled Caveat Brush)")
    parser.add_argument("--output", type=Path, default=ASSETS / "wayne-and-sherry.png",
                        help="Output PNG (default: bundled watermark path)")
    parser.add_argument("--size", type=int, default=62, help="Font size at 2x scale (62 renders at 31 px)")
    parser.add_argument("--opacity", type=float, default=0.5, help="White lettering opacity, 0 to 1")
    parser.add_argument("--shadow-alpha", type=int, default=90, help="Shadow alpha, 0 to 255 (default: 90)")
    args = parser.parse_args()
    if args.size <= 0 or not 0 <= args.opacity <= 1 or not 0 <= args.shadow_alpha <= 255:
        parser.error("Use a positive size, opacity in [0, 1] and shadow alpha in [0, 255]")
    if not args.text.strip() or args.text.splitlines() != [args.text]:
        parser.error("Provide a single visible line of text")
    try:
        result = watermark(args.text, args.font, args.size, args.opacity, args.shadow_alpha)
        args.output.parent.mkdir(parents=True, exist_ok=True)
        result.save(args.output, format="PNG")
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    print(f"{args.output.name} ({result.width} x {result.height}, RGBA)")


if __name__ == "__main__":
    main()
