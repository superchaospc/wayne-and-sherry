"""Create a work order. Review the source before choosing an unspecified narrator."""
import argparse
import json

from prepare_music import MASTER

OPENINGS = {
    "sherry": "Today, Wayne challenged me to",
    "wayne": "Today, I challenged Sherry to",
}
HAND_VOICE = {"female": "sherry", "male": "wayne", "unclear": "sherry"}
ENDING = ("Done and dusted.", "Out of this world!")


def opening_prefix(voice):
    return OPENINGS[voice]


def episode(options=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--voice", choices=OPENINGS, help="Explicit user selection takes precedence")
    parser.add_argument("--hands", choices=HAND_VOICE, help="Agent's visual review of the main cook")
    parser.add_argument("--mirror", action="store_true", help="Explicit request to flip the clean plate once")
    music = parser.add_mutually_exclusive_group()
    music.add_argument("--music", default=MASTER, help="User-requested alternate track")
    music.add_argument("--no-music", dest="music", action="store_const", const=None)
    args = parser.parse_args(options)
    voice = args.voice or HAND_VOICE.get(args.hands)
    if args.voice:
        reason = "explicit"
    elif args.hands is None:
        reason = "review_required"
    else:
        reason = "fallback" if args.hands == "unclear" else "hands"
    brief = "Review the main cook's hands before writing or synthesizing dialogue."
    if voice:
        perspective = ("Name Wayne only once, in the opening." if voice == "sherry" else
                       "Describe what Sherry does using she/her.")
        brief = (f"Speak as {voice.title()}. Start with '{opening_prefix(voice)} ...' and name the dish. "
                 f"{perspective} Follow Sherry's steps and show how the dish turns out. "
                 "Use only challenges supported by the footage.")
    return {
        "skill": "wayne-and-sherry",
        "brand": "Wayne & Sherry",
        "watermark_text": "Wayne & Sherry | Chinese Home Cooking",
        "watermark_font_px": 31,
        "voice": voice,
        "voice_source": reason,
        "music": args.music,
        "dynamic_watermark_tool": "Watermark Remover",
        "mirror": args.mirror,
        "clean_plate_filter": "hflip" if args.mirror else "null",
        "opening_subject": {"sherry": "Wayne", "wayne": "I"}.get(voice),
        "opening_prefix": opening_prefix(voice) if voice else None,
        "opening_brief": brief,
        "description_brief": ("Wayne challenged Sherry to ... Name the same dish and goal as the "
                              "narration, then show how she met the challenge with one detail "
                              "from the footage."),
        "ending": list(ENDING),
    }


if __name__ == "__main__":
    print(json.dumps(episode(), indent=2))
