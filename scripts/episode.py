"""Create a work order. Review the source before choosing an unspecified narrator."""
import argparse
import json

from prepare_music import MASTER
from branding import COVER_SUBTITLE, WATERMARK

CHALLENGER = {"sherry": "Wayne", "wayne": "Sherry"}
HAND_VOICE = {"female": "sherry", "male": "wayne", "unclear": "sherry"}
ENDING = ("Done and dusted.", "Out of this world!")
FIRST_SHOT = (
    "Open on the finished dish being brought to the table (money shot). "
    "Show the whole dish from frame zero, before any detail shots. "
    "If no serving shot exists, use the clearest moving shot of the whole finished dish. "
    "Check the first shot in the final video and record the source timecode."
)


HUMOR_STYLE = {
    "sherry": ("Tease with a smile. Pause briefly before the key word, soften your voice, "
               "then return to the recipe. Name Wayne only in the opening."),
    "wayne": ("Keep a straight face. Explain the technique, pause for the action, then land "
              "a short, self-deprecating punchline in a deadpan voice."),
}


def humor_brief(voice):
    if voice is None:
        return None
    return ("By default, write an original, lightly risqué double entendre for this footage. "
            "Let a real cooking action reveal the joke after the challenge and before the fixed ending. "
            "Keep quantities and steps clear. Rewrite the joke and delivery when the narrator changes. "
            "Time captions to the spoken words without revealing the punchline early. "
            + HUMOR_STYLE[voice])


def opening_prefix(voice):
    return f"{CHALLENGER[voice]} challenged me to"


def episode(options=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--voice", choices=CHALLENGER, help="Explicit user selection takes precedence")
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
    description = None
    if voice:
        brief = (f"Speak as {voice.title()}. Start with '{opening_prefix(voice)} ...' and name the dish. "
                 "Follow the challenge with one short remark, then cut straight to the first cooking step. "
                 "Describe your own steps in the first person. Show how the dish turns out. "
                 "Use only challenges supported by the footage.")
        if voice == "sherry":
            brief += " Name Wayne only once, in the opening."
        description = (f"{CHALLENGER[voice]} challenged {voice.title()} to ... "
                       "Name the same dish and goal as the narration, then show how the cook "
                       "met the challenge with one detail from the footage.")
    return {
        "skill": "wayne-and-sherry",
        "brand": "Wayne & Sherry",
        "watermark_text": WATERMARK,
        "cover_subtitle": COVER_SUBTITLE,
        "watermark_font_px": 31,
        "voice": voice,
        "voice_source": reason,
        "music": args.music,
        "delivery_checks": [
            "Use the Chinese dish name and YYYYMMDD for both the folder and MP4 stem.",
            "Dual-zone ASS: narration (540,1388), ingredients left at x=60. Never patch generated ASS.",
            "Check gaps on clean narration. Recut or rewrite any pause over one second.",
            "Use mix_episode.py. Solo each kitchen cue. Exclude source music, singing and dialogue.",
            "Verify the final MP4 against the mix receipt before copying it to either drive.",
        ],
        "hard_subtitle_provider": "HitPaw",
        "shot_review": (
            "Remove entire shots showing faces, heads or presenters. Remove all advertising "
            "shots, product pitches and promotional calls to action. Keep hands-only cooking. "
            "Scan every frame of the rough cut and final MP4 for faces. Review every shot "
            "for promotions and inspect both sides of each cut. Record exclusions and results."
        ),
        "revision_brief": (
            "Keep the latest delivery for this episode. Verify the complete replacement and "
            "its SHA-256 manifest on every delivery drive before removing superseded files. "
            "Preserve sources, project files and any versions requested side by side."
        ),
        "dynamic_watermark_tool": "Watermark Remover",
        "mirror": args.mirror,
        "clean_plate_filter": "hflip" if args.mirror else "null",
        "opening_subject": CHALLENGER.get(voice),
        "opening_prefix": opening_prefix(voice) if voice else None,
        "opening_brief": FIRST_SHOT + " " + brief,
        "humor_brief": humor_brief(voice),
        "description_brief": description,
        "ending": list(ENDING),
    }


if __name__ == "__main__":
    print(json.dumps(episode(), indent=2))
