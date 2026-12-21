"""Create a fresh work order without calling a paid service or editing media."""
import argparse
import json

from prepare_music import MASTER

OPENING_PREFIX = "Today, Wayne"
ENDING = ("Done and dusted.", "Out of this world!")


def episode(options=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--voice", choices=("sherry", "wayne"), default="sherry")
    parser.add_argument("--mirror", action="store_true", help="Explicit request to flip the clean plate once")
    music = parser.add_mutually_exclusive_group()
    music.add_argument("--music", default=MASTER, help="User-requested alternate track")
    music.add_argument("--no-music", dest="music", action="store_const", const=None)
    args = parser.parse_args(options)
    return {
        "skill": "wayne-and-sherry",
        "brand": "Wayne & Sherry",
        "watermark_text": "Wayne & Sherry | Chinese Home Cooking",
        "watermark_font_px": 31,
        "voice": args.voice,
        "music": args.music,
        "dynamic_watermark_tool": "Watermark Remover",
        "mirror": args.mirror,
        "clean_plate_filter": "hflip" if args.mirror else "null",
        "opening_subject": "Wayne",
        "opening_prefix": OPENING_PREFIX,
        "opening_brief": "From Sherry's perspective, say what Wayne asked or challenged her to cook in the first sentence.",
        "ending": list(ENDING),
    }


if __name__ == "__main__":
    print(json.dumps(episode(), indent=2))
