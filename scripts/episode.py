"""Create a work order. Review the source before choosing an unspecified narrator."""
import argparse
import json

from prepare_music import MASTER

PARTNER = {"sherry": "Wayne", "wayne": "Sherry"}
HAND_VOICE = {"female": "sherry", "male": "wayne", "unclear": "sherry"}
ENDING = ("Done and dusted.", "Out of this world!")


def opening_prefix(voice):
    return f"Today, {PARTNER[voice]}"


def episode(options=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--voice", choices=PARTNER, help="Explicit user selection takes precedence")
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
    partner = PARTNER.get(voice)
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
        "opening_subject": partner,
        "opening_prefix": opening_prefix(voice) if voice else None,
        "opening_brief": (f"Speak as {voice.title()} in the first person. In the first sentence, "
                          f"say what {partner} asked or challenged you to cook." if voice else
                          "Review the main cook's hands before writing or synthesizing dialogue."),
        "ending": list(ENDING),
    }


if __name__ == "__main__":
    print(json.dumps(episode(), indent=2))
