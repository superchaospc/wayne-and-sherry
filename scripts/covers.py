#!/usr/bin/env python3
"""Typeset matched mobile covers from a lightly retouched cooking still."""
import argparse
import io
import math
import os
from pathlib import Path
import subprocess
import tempfile

from PIL import Image, ImageDraw, ImageFont, ImageOps

from branding import COVER_SUBTITLE

FONT = Path(__file__).resolve().parents[1] / "assets" / "Anton-Regular.ttf"
COVER_NAMES = ("Cover-3x4.jpg", "Cover-9x16.jpg")


def poster(frame, height, center):
    # Design at 1080 wide, then downsample once for the smaller deliverable.
    width = 1080
    im = ImageOps.fit(frame, (width, height), method=Image.Resampling.LANCZOS, centering=(center, 0.36 if height == 1440 else 0.5))
    fade = Image.new("L", (1, height))
    fade.putdata([round(165 * max(0, min(1, (.31 - y/height)/.24))) for y in range(height)])
    im.paste((8, 15, 16), (0, 0, width, height), fade.resize(im.size))
    draw = ImageDraw.Draw(im)
    cream, yellow = (255, 248, 232), (255, 211, 41)
    title_text="WAYNE & SHERRY"
    size=round(935*200/ImageFont.truetype(str(FONT),200).getlength(title_text))
    title=ImageFont.truetype(str(FONT),size)
    x=(width-title.getlength(title_text))/2
    top=222 if height==1920 else 148
    draw.text((x,top),"WAYNE &",font=title,fill=cream,anchor="lt")
    draw.text((x+title.getlength("WAYNE & "),top),"SHERRY",font=title,fill=yellow,anchor="lt")
    sub=ImageFont.truetype(str(FONT),55)
    text,tracking=COVER_SUBTITLE,4.0
    line_width=sum(sub.getlength(c) for c in text)+tracking*(len(text)-1)
    start=(width-line_width)/2
    pen=start
    y=top+title.getbbox(title_text,anchor="lt")[3]+24
    for char in text:
        draw.text((pen,y),char,font=sub,fill=cream,anchor="lt")
        pen+=sub.getlength(char)+tracking
    draw.line((x+4,y+23,start-27,y+23),fill=cream,width=3)
    draw.line((width-start+27,y+23,width-x-4,y+23),fill=cream,width=3)
    return im.resize((720, height*2//3), Image.Resampling.LANCZOS)


def crop_preview(directory):
    """Show the delivered JPEGs and their actual card crops at the same scale."""
    with Image.open(directory / COVER_NAMES[0]) as short, Image.open(directory / COVER_NAMES[1]) as tall:
        panels = (
            ("3:4   FULL", short),
            ("3:4   TRIM 48 PX EACH END", short.crop((0, 48, 720, 912))),
            ("9:16   FULL", tall),
            ("SHORTS   2:3 CENTER CROP", tall.crop((0, 100, 720, 1180))),
        )
        panel_width, gutter, label_height = 288, 14, 36
        sheet = Image.new("RGB", (4 * panel_width + 5 * gutter, 512 + label_height + gutter * 2),
                          (22, 29, 30))
        draw = ImageDraw.Draw(sheet)
        label_font = ImageFont.truetype(str(FONT), 17)
        for index, (label, image) in enumerate(panels):
            x = gutter + index * (panel_width + gutter)
            draw.text((x, gutter), label, font=label_font, fill=(255, 248, 232), anchor="lt")
            height = round(image.height * panel_width / image.width)
            sheet.paste(image.resize((panel_width, height), Image.Resampling.LANCZOS),
                        (x, gutter + label_height))
        return sheet


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("source", type=Path, help="Retouched cooking still, or a source video")
    p.add_argument("seconds", type=float, nargs="?", help="Video mode only: source timestamp")
    p.add_argument("output", type=Path)
    p.add_argument("--center", type=float, default=.48, help="Horizontal crop bias, 0 to 1")
    p.add_argument("--preview", action="store_true", help="Also write the four-panel Cover-preview.jpg")
    args = p.parse_args()
    if not 0 <= args.center <= 1:
        p.error("Center must be between 0 and 1")
    if args.seconds is None:
        with Image.open(args.source) as artwork:
            frame = ImageOps.exif_transpose(artwork).convert("RGB")
    else:
        if not math.isfinite(args.seconds) or args.seconds < 0:
            p.error("Invalid timestamp")
        data = subprocess.check_output(["ffmpeg", "-nostdin", "-v", "error", "-ss", str(args.seconds),
            "-i", str(args.source), "-frames:v", "1", "-f", "image2pipe", "-c:v", "png", "-"])
        if not data:
            p.error("No frame at the requested timestamp")
        frame = Image.open(io.BytesIO(data)).convert("RGB")
    args.output.mkdir(parents=True, exist_ok=True)
    names = list(COVER_NAMES)
    with tempfile.TemporaryDirectory(dir=args.output) as tmp:
        work = Path(tmp)
        for height, name in zip((1440, 1920), COVER_NAMES):
            poster(frame, height, args.center).save(work / name, quality=92, subsampling=0)
        if args.preview:
            preview_name = "Cover-preview.jpg"
            crop_preview(work).save(work / preview_name, quality=92, subsampling=0)
            names.append(preview_name)
        installed = []
        try:
            for name in names:
                os.link(work/name, args.output/name)
                installed.append(args.output/name)
        except OSError:
            for path in installed:
                path.unlink()
            raise
    print(*installed, sep="\n")


if __name__ == "__main__":
    main()
