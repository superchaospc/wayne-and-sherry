"""Check a delivery directory against its subtitle timeline and SHA-256 manifest."""

import argparse
from datetime import datetime
from fractions import Fraction
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys

sys.dont_write_bytecode = True
from continuous_subtitles import ass_events, file_digest, parse_time
from episode import CHALLENGER, ENDING, opening_prefix
from mix_episode import check_mix
from prepare_music import MASTER


def probe(path):
    return json.loads(subprocess.check_output(["ffprobe", "-v", "error", "-show_streams",
                      "-show_format", "-of", "json", str(path.resolve())]))


def stream(info, kind):
    return next((s for s in info["streams"] if s["codec_type"] == kind), {})


def duration(track):
    if "duration_ts" in track:
        return int(track["duration_ts"]) * Fraction(track["time_base"])
    return Fraction(track["duration"])


def decode(path):
    result = subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-xerror", "-i", str(path.resolve()),
                             "-f", "null", "-"], stderr=subprocess.PIPE, text=True)
    if result.returncode or result.stderr.strip():
        raise ValueError("Decode failed: " + (result.stderr.strip() or str(result.returncode)))


def inspect_video(path):
    info = probe(path)
    v, a = stream(info, "video"), stream(info, "audio")
    if sum(s["codec_type"] == "audio" for s in info["streams"]) != 1:
        raise ValueError("Expected exactly one mixed audio stream")
    if path.suffix.lower() != ".mp4" or "mp4" not in info["format"]["format_name"].split(","):
        raise ValueError("Expected an MP4 container")
    if not a or (v.get("width"), v.get("height"), v.get("sample_aspect_ratio")) != (1080, 1920, "1:1"):
        raise ValueError("Expected 1080x1920 square pixels and a mixed audio stream")
    if any(v.get(key) != "bt709" for key in ("color_space", "color_transfer", "color_primaries")):
        raise ValueError("Missing BT.709 matrix, transfer or primaries")
    vd, ad = duration(v), duration(a)
    vs, ats = (Fraction(t["start_time"]) for t in (v, a))
    if min(vd, ad, Fraction(v["avg_frame_rate"])) <= 0:
        raise ValueError("Invalid stream duration or frame rate")
    if max(abs(vd - ad), abs(vs - ats), abs((vs + vd) - (ats + ad))) >= Fraction(1, 20):
        raise ValueError("Audio and video differ by at least 0.05 s")
    decode(path)
    return v, a


def read_srt(srt):
    blocks = re.split(r"\n\s*\n", srt.read_text(encoding="utf-8-sig").strip())
    subtitles = []
    for i, block in enumerate(blocks, 1):
        lines = block.splitlines()
        if len(lines) < 3 or lines[0].strip() != str(i):
            raise ValueError(f"Invalid SRT block {i}")
        edges = lines[1].split(" --> ")
        if len(edges) != 2:
            raise ValueError(f"Invalid SRT timing in block {i}")
        subtitles.append((*[parse_time(t, srt=True) for t in edges], "\n".join(lines[2:]).strip()))
    return subtitles


def subtitles(ass, srt, seconds):
    events = ass_events(ass, ingredients=False)
    subtitles = read_srt(srt)
    if events != subtitles:
        raise ValueError("ASS and SRT timestamps or text differ")
    if events[0][0] or any(a[1] != b[0] for a, b in zip(events, events[1:])):
        raise ValueError("Subtitles must start at zero and meet at every boundary")
    if not seconds * 1000 <= events[-1][1] <= seconds * 1000 + 20:
        raise ValueError("Last subtitle must reach video end within centisecond padding")
    details = {"cues": len(events), "last_end_ms": events[-1][1]}
    groups = ass_events(ass, ingredients=True)
    if groups:
        if groups != read_srt(srt.with_name("ingredients.srt")):
            raise ValueError("Ingredient ASS and SRT timings or text differ")
        if groups[-1][1] > seconds * 1000 + 10 or any(
                a[1] > b[0] for a, b in zip(groups, groups[1:])):
            raise ValueError("Ingredient lists overlap or extend past the video")
        details["ingredient_groups"] = len(groups)
    return details


def dialogue_voice(order=None, voice=None, *, legacy=False):
    if order is None:
        if voice is None:
            raise ValueError("Supply --episode or --voice to verify the opening")
        return voice
    row = json.loads(order.read_text(encoding="utf-8"))
    if not isinstance(row, dict) or row.get("voice") not in tuple(CHALLENGER):
        raise ValueError("Expected a work order with a sherry or wayne voice")
    if not legacy and row.get("opening_prefix", opening_prefix(row["voice"])) != opening_prefix(row["voice"]):
        raise ValueError("The work order opening does not match the narrator")
    return row["voice"]


def check_dialogue(cues, voice):
    """Allow a wrapped opening but require two separate closing captions."""
    lines = [" ".join(text.upper().split()) for _, _, text in cues]
    opening = " ".join(lines[:-2])
    expected_start = opening_prefix(voice)
    prefix = expected_start.upper()
    if not opening.startswith(prefix + " "):
        raise ValueError(f"Start with '{expected_start} ...' and the cooking challenge")
    if voice == "sherry" and len(re.findall(r"\bWAYNE\b", opening)) != 1:
        raise ValueError("Sherry should name Wayne only once, in the opening")
    expected = [line.rstrip(".!").upper() for line in ENDING]
    if lines[-2:] != expected:
        raise ValueError("End with separate captions: " + " / ".join(expected))
    return {"voice": voice, "opening": expected_start, "ending": expected}


def poster(path, size):
    try:
        from PIL import Image
    except ImportError:
        v = stream(probe(path), "video")
        if v.get("codec_name") != "mjpeg" or (v.get("width"), v.get("height")) != size:
            raise ValueError(f"Expected JPEG at {size[0]}x{size[1]}")
        decode(path)
    else:
        with Image.open(path) as image:
            if image.format != "JPEG" or image.size != size:
                raise ValueError(f"Expected JPEG at {size[0]}x{size[1]}")
            image.load()
    return f"JPEG {size[0]}x{size[1]}"


def copy_txt(path, required_tags=("#chinesefood", "#cooking", "#recipe"), *, voice=None, legacy=False):
    lines = path.read_text(encoding="utf-8-sig").rstrip().splitlines()
    if not lines or not lines[0].strip():
        raise ValueError("The first line must contain the episode title")
    if len(lines) < 5 or lines[1].strip() or lines[-2].strip():
        raise ValueError("Separate the title, body and final hashtag line with blank lines")
    body = " ".join(" ".join(lines[2:-2]).split())
    if not body:
        raise ValueError("Missing description body")
    if re.search(r"(?i)\balone\b|#\w*alone", " ".join(lines)):
        raise ValueError("Remove legacy single-person branding from social copy")
    if not legacy:
        roles = set()
        for cook, challenger in CHALLENGER.items():
            if re.search(rf"\b{challenger}(?: (?:challenged|challenges) {cook} to |"
                         rf"['’]s challenge for {cook}\b\W+)\w", body, re.I):
                roles.add(cook)
        if len(roles) != 1 or (voice and roles != {voice}):
            raise ValueError("The description must show the narrator accepting the other cook's challenge")
    title = lines[0].strip()
    if not re.search(r"(?i)wayne\s*(?:&|and)\s*sherry", title):
        raise ValueError("Include Wayne & Sherry in the title")
    tags = lines[-1].split()
    missing = [t for t in required_tags if t not in tags]
    if missing:
        raise ValueError("Missing required social tags: " + " ".join(missing))
    return {"file": path.name, "title": title, "tags": tags}


def hashes(folder, manifest, required):
    checked = set()
    for line in manifest.read_text(encoding="utf-8-sig").splitlines():
        if not line.strip():
            continue
        match = re.fullmatch(r"([\da-fA-F]{64}) [ *](.+)", line)
        if not match:
            raise ValueError("Malformed SHA-256 manifest entry")
        name = Path(match[2])
        path = (folder / name).resolve()
        if name.is_absolute() or not path.is_relative_to(folder) or path in checked:
            raise ValueError(f"Unsafe or repeated manifest entry: {name}")
        digest = hashlib.sha256()
        with path.open("rb") as handle:
            for chunk in iter(lambda: handle.read(1024 * 1024), b""):
                digest.update(chunk)
        if digest.hexdigest() != match[1].lower():
            raise ValueError(f"SHA-256 mismatch: {name}")
        checked.add(path)
    missing = {p.resolve() for p in required} - checked
    if missing:
        raise ValueError("Missing manifest entries: " + ", ".join(sorted(p.name for p in missing)))
    return {"verified_files": len(checked)}


def choose(folder, supplied, preferred, matches):
    if supplied:
        return folder / supplied
    if (folder / preferred).is_file():
        return folder / preferred
    if len(matches) != 1:
        raise ValueError(f"Specify the filename for {preferred} ({len(matches)} candidates)")
    return matches[0]


def check_pixels(video, ass, path):
    report = json.loads(path.read_text(encoding="utf-8"))
    if (report.get("pass") is not True or report.get("video_sha256") != file_digest(video)
            or report.get("ass_sha256") != file_digest(ass)
            or report["total_frames"] <= 0 or report["total_frames"] != report["covered_frames"]):
        raise ValueError("Re-run continuous_subtitles.py verify on this MP4 and ASS")
    if ass_events(ass, ingredients=True) and not report.get("ingredients", {}).get("pass"):
        raise ValueError("Missing dual-zone ingredient pixel review")
    return {"verified_frames": report["total_frames"]}


def delivery_video(folder, supplied=None):
    expected = folder / (folder.name + ".mp4")
    candidates = [p for p in folder.iterdir() if p.suffix.lower() == ".mp4" and not p.name.startswith(".")]
    if (not re.fullmatch(r"(?=.*[\u3400-\u9fff]).+[0-9]{8}", folder.name)
            or (supplied and supplied != expected.name) or candidates != [expected]):
        raise ValueError("Use <中文菜名YYYYMMDD>/<中文菜名YYYYMMDD>.mp4 with exactly one film")
    datetime.strptime(folder.name[-8:], "%Y%m%d")
    return expected


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path, help="Delivery directory; overrides below are relative to it")
    parser.add_argument("--video", help="Must match the dish and date on the folder")
    parser.add_argument("--mix-report", type=Path, help="Work copy of mix-review.json from mix_episode.py")
    parser.add_argument("--pixel-report", type=Path, help="Work copy of pixels.json from continuous_subtitles.py verify")
    parser.add_argument("--ass", default="en_subtitles.ass")
    parser.add_argument("--srt", default="en_subtitles.srt")
    parser.add_argument("--poster-3x4", help="JPEG; auto-detected by 3x4 or 3-4 in its name")
    parser.add_argument("--poster-9x16", help="JPEG; auto-detected by 9x16 or 9-16 in its name")
    parser.add_argument("--copy-txt", help="Social copy TXT; auto-detected if 'Title and Description.txt' exists")
    dialogue = parser.add_mutually_exclusive_group()
    dialogue.add_argument("--episode", type=Path, help="Read the narrator from the episode JSON")
    dialogue.add_argument("--voice", choices=CHALLENGER, help="Narrator for a standalone check")
    parser.add_argument("--legacy-dialogue", action="store_true",
                        help="Preserve existing dialogue for partial revisions of older episodes")
    parser.add_argument("--legacy-copy", action="store_true",
                        help="Preserve the original description on partial revisions of older episodes")
    parser.add_argument("--manifest", help="Default SHA256SUMS.txt or SHA256SUMS")
    parser.add_argument("--json", nargs="?", const="-", metavar="FILE", help="Write JSON (default stdout)")
    args = parser.parse_args()
    folder = args.directory.resolve()
    report = {}

    def check(name, operation):
        try:
            report[name] = {"pass": True, "details": operation()}
        except (TypeError, ValueError, RuntimeError, OSError, IndexError, KeyError, subprocess.SubprocessError) as exc:
            report[name] = {"pass": False, "error": str(exc)}

    required = [folder / args.ass, folder / args.srt]
    seconds = None

    def video_check():
        nonlocal seconds
        path = delivery_video(folder, args.video)
        required.append(path)
        v, a = inspect_video(path)
        seconds = duration(v)
        return {"file": path.name, "video_seconds": float(seconds), "audio_seconds": float(duration(a)),
                "fps": v["avg_frame_rate"], "dimensions": "1080x1920", "decode_errors": 0}

    check("video", video_check)

    def caption_check():
        if seconds is None:
            raise ValueError("Video duration unavailable for subtitle check")
        details = subtitles(required[0], required[1], seconds)
        if "ingredient_groups" in details:
            required.append(required[1].with_name("ingredients.srt"))
        elif (folder / "ingredients.srt").exists():
            raise ValueError("ingredients.srt present without an Ingredients layer")
        return details

    check("subtitles", caption_check)
    check("burned_subtitles", lambda: check_pixels(delivery_video(folder, args.video), required[0],
                                                   args.pixel_report or folder.parent / "pixels.json"))
    order = args.episode
    if not order and not args.voice and (folder.parent / "episode.json").is_file():
        order = folder.parent / "episode.json"
    def audio_check():
        music = json.loads(order.read_text(encoding="utf-8"))["music"] if order else MASTER
        receipt = args.mix_report or folder.parent / "mix-review.json"
        return check_mix(delivery_video(folder, args.video), receipt, music)

    check("approved_mix", audio_check)
    if not args.legacy_dialogue:
        check("dialogue", lambda: check_dialogue(
            read_srt(required[1]), dialogue_voice(order, args.voice)))
    files = list(folder.glob("*"))
    covers = []
    for ratio, override, size in [("3x4", args.poster_3x4, (720, 960)), ("9x16", args.poster_9x16, (720, 1280))]:
        pattern = ratio.replace("x", "[x×_-]")
        candidates = [p for p in files if re.search(pattern, p.stem, re.I)
                      and p.suffix.lower() in (".jpg", ".jpeg", ".png", ".webp")]
        covers.append((ratio, override, size, candidates))
    for ratio, override, size, candidates in covers:
        def cover_check():
            path = choose(folder, override, f"poster-{ratio}.jpg", candidates)
            required.append(path)
            return poster(path, size)
        check("poster_" + ratio, cover_check)
    copy_path = folder / (args.copy_txt or "Title and Description.txt")
    required.append(copy_path)
    def social_check():
        if args.legacy_copy:
            return copy_txt(copy_path, legacy=True)
        voice = dialogue_voice(order, args.voice, legacy=args.legacy_dialogue)
        return copy_txt(copy_path, voice=voice)

    check("social_copy", social_check)
    manifest = folder / (args.manifest or ("SHA256SUMS" if (folder / "SHA256SUMS").is_file()
                                          and not (folder / "SHA256SUMS.txt").is_file() else "SHA256SUMS.txt"))
    check("sha256", lambda: hashes(folder, manifest, required))
    ok = all(row["pass"] for row in report.values())
    output = json.dumps({"pass": ok, "checks": report}, indent=2, ensure_ascii=False)
    for name, row in report.items():
        print(f"{'OK' if row['pass'] else 'FAIL'}  {name}  {row.get('details', row.get('error'))}",
              file=sys.stderr if args.json == "-" else sys.stdout)
    if args.json == "-":
        print(output)
    elif args.json:
        target = Path(args.json)
        if target.resolve() in {p.resolve() for p in required + [manifest, copy_path]}:
            parser.exit(1, "Report filename collides with an input\n")
        target.write_text(output + "\n", encoding="utf-8")
    return int(not ok)


if __name__ == "__main__":
    sys.exit(main())
