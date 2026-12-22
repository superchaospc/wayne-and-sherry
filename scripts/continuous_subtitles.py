"""Build continuous English captions or verify their burned-in pixels and timing."""

import argparse
from bisect import bisect_left, bisect_right
from contextlib import ExitStack, contextmanager
from decimal import Decimal, ROUND_CEILING, ROUND_HALF_UP
from fractions import Fraction
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile


HEADER = """[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
ScaledBorderAndShadow: yes
WrapStyle: 2
YCbCr Matrix: TV.709

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Default,{font},{fontsize},&H00FFFFFF,&H00FFFFFF,&H001C1718,&H80090000,-1,0,0,0,100,100,0.2,0,1,3.5,1.3,5,40,40,0,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""


def number(value, field):
    try:
        result = Decimal(str(value))
    except ArithmeticError as exc:
        raise ValueError(f"Invalid {field}: {value}") from exc
    if not result.is_finite() or result < 0:
        raise ValueError(f"{field} must be a finite nonnegative number")
    return result


def timestamp(cs, srt=False):
    minutes, sec = divmod(cs // 100, 60)
    hours, minutes = divmod(minutes, 60)
    if srt:
        return f"{hours:02}:{minutes:02}:{sec:02},{cs % 100 * 10:03}"
    return f"{hours}:{minutes:02}:{sec:02}.{cs % 100:02}"


def format_grams(caption):
    """Keep gram quantities together, even in uppercase or wrapped captions."""
    return re.sub(r"(?<=\d)\s*(?:grams?|g)\b", "g", caption, flags=re.IGNORECASE)


INGREDIENT_STYLE = (
    "Style: Ingredients,Arial Narrow,57,&H00FFFFFF,&H00FFFFFF,&H001C1718,&H80090000,"
    "-1,0,0,0,96,100,0.2,0,1,3.0,1.5,4,0,0,0,1"
)


def ingredient_events(data, duration):
    """Map half-open output frame ranges to ASS ticks without slipping a frame."""
    groups = data.get("ingredients", [])
    if not isinstance(groups, list):
        raise ValueError("ingredients must be an array")
    if not groups:
        return []
    try:
        fps = Fraction(str(data["fps"]))
    except (KeyError, ValueError, ZeroDivisionError) as exc:
        raise ValueError("Provide the locked CFR fps, e.g. 30 or 30000/1001") from exc
    if not 0 < fps <= 100:
        raise ValueError("ASS centiseconds require 0 < fps <= 100")
    x = number(data.get("ingredient_x", 60), "ingredient_x")
    if x != 60:
        raise ValueError("Use the dual-zone left anchor ingredient_x=60")
    result = []
    previous = 0
    for row in groups:
        if not isinstance(row, dict):
            raise ValueError("Each ingredient group must be an object")
        first, stop = row.get("start_frame"), row.get("end_frame")
        if (type(first) is not int or type(stop) is not int or not previous <= first < stop
                or (stop - 1) / fps >= Fraction(duration)
                or stop / fps > Fraction(duration) + Fraction(1, 1000)):
            raise ValueError("Use ordered, non-overlapping ingredient frame ranges within the cut")
        previous = stop
        y = number(row.get("cy"), "ingredient cy")
        lines = row.get("lines")
        if not isinstance(lines, list) or not lines or any(
                not isinstance(line, str) or not line.strip() or re.search(r"[{}\\\r\n]", line)
                for line in lines):
            raise ValueError("Use a nonempty list of plain ingredient lines")
        if not 0 < y < 960:
            raise ValueError("Ingredient cy must be in the upper half")
        caption = "\n".join(format_grams(line.strip()) for line in lines)
        position = rf"{{\an4\pos({x:f},{y:f})\blur0.35}}"
        result.append((first * 100 // fps, stop * 100 // fps, position, caption))
    return result


def build(args):
    data = json.loads(args.cues.read_text(encoding="utf-8-sig"), parse_float=Decimal)
    if isinstance(data, list):
        data = {"cues": data}
    if not isinstance(data, dict) or not isinstance(data.get("cues"), list) or not data["cues"]:
        raise ValueError("Expected a nonempty cues array")
    cues = data["cues"]
    starts, captions = [], []
    previous = None
    for i, row in enumerate(cues, 1):
        if not isinstance(row, dict):
            raise ValueError(f"Cue {i} must be an object")
        start = number(row.get("start"), f"cue {i} start")
        if previous is not None and start <= previous:
            raise ValueError(f"Cue {i} starts out of order")
        previous = start
        starts.append(int((100 * start).to_integral_value(rounding=ROUND_HALF_UP)))
        caption = row.get("subtitle", row.get("text"))
        if not isinstance(caption, str):
            raise ValueError(f"Cue {i} needs text or subtitle")
        caption = "\n".join(caption.replace(r"\N", "\n").strip().splitlines())
        if not caption or any(ch in caption for ch in "{}\\") or any(not s.strip() for s in caption.splitlines()):
            raise ValueError(f"Cue {i} needs plain text with nonempty lines")
        caption = caption.rstrip(".!?").strip().upper()
        if not caption:
            raise ValueError(f"Cue {i} has no visible text")
        captions.append(format_grams(caption))

    duration = number(args.video_duration or data.get("video_duration", cues[-1].get("end")),
                      "video_duration (or supply --video-duration)")
    if duration <= previous:
        raise ValueError("video_duration must follow the last cue start")
    starts[0] = 0
    if any(b <= a for a, b in zip(starts, starts[1:])) or Decimal(starts[-1]) >= duration * 100:
        raise ValueError("A cue collapsed after rounding to ASS centiseconds")
    groups = ingredient_events(data, duration)
    # One rounded-up tick already covers the final picture.
    terminal = int((100 * duration).to_integral_value(rounding=ROUND_CEILING))
    font = data.get("font", "Arial")
    if not isinstance(font, str) or not font.strip() or any(c in font for c in ",\r\n"):
        raise ValueError("Invalid ASS font name")
    size = number(data.get("fontsize", 54 if groups else 70), "fontsize")
    cx = number(data.get("cx", 540), "cx")
    cy = number(data.get("cy", 1388 if groups else 423), "cy")
    if groups and (cx, cy) != (540, 1388):
        raise ValueError("Use the dual-zone narration anchor (540,1388)")
    if not size or cx >= 1080 or cy >= 1920:
        raise ValueError("Use a positive fontsize and an anchor inside 1080x1920")
    position = rf"{{\an5\pos({cx:f},{cy:f})\blur0.35}}"
    ass = [HEADER.format(font=font, fontsize=format(size, "f"))]
    srt = []
    for i, (a, b, caption) in enumerate(zip(starts, starts[1:] + [terminal], captions), 1):
        visible = caption.replace("\n", r"\N")
        ass.append(f"Dialogue: 0,{timestamp(a)},{timestamp(b)},Default,,0,0,0,,{position}{visible}")
        srt.append(f"{i}\n{timestamp(a, True)} --> {timestamp(b, True)}\n{caption}\n")
    lists = []
    if groups:
        ass[0] = ass[0].replace("\n\n[Events]", "\n" + INGREDIENT_STYLE + "\n\n[Events]")
        for i, (a, b, anchor, text) in enumerate(groups, 1):
            visible = text.replace("\n", r"\N")
            ass.append(f"Dialogue: 1,{timestamp(a)},{timestamp(b)},Ingredients,,0,0,0,,{anchor}{visible}")
            lists.append(f"{i}\n{timestamp(a, True)} --> {timestamp(b, True)}\n{text}\n")
    args.out_dir.mkdir(parents=True, exist_ok=True)
    if not lists and (args.out_dir / "ingredients.srt").exists():
        raise ValueError("Existing ingredients.srt in single-track output, use a fresh directory")
    if lists:
        (args.out_dir / "ingredients.srt").write_text("\n".join(lists), encoding="utf-8")
    (args.out_dir / "en_subtitles.ass").write_text("\n".join(ass) + "\n", encoding="utf-8")
    (args.out_dir / "en_subtitles.srt").write_text("\n".join(srt), encoding="utf-8")


def parse_time(value, srt=False):
    pattern = r"(\d+):([0-5]\d):([0-5]\d),(\d{3})" if srt else r"(\d+):([0-5]\d):([0-5]\d)\.(\d{2})"
    match = re.fullmatch(pattern, value.strip())
    if not match:
        raise ValueError(f"Invalid subtitle timestamp: {value}")
    h, m, s, fraction = map(int, match.groups())
    return (3600 * h + 60 * m + s) * 1000 + fraction * (1 if srt else 10)


def check_layout(path):
    """Check the actual ASS even when it was edited after build or a custom band was supplied."""
    rows = [s.split(",", 9) for s in path.read_text(encoding="utf-8-sig").splitlines()
            if s.startswith("Dialogue:")]
    if not rows or any(len(row) != 10 for row in rows):
        raise ValueError("Missing or malformed ASS Dialogue")
    dual = any(row[3].strip() == "Ingredients" for row in rows)
    if not dual:
        return
    for row in rows:
        group = row[3].strip() == "Ingredients"
        anchor = re.fullmatch(r"\{\\an([45])\\pos\((\d+(?:\.\d+)?),(\d+(?:\.\d+)?)\)"
                              r"(?:\\blur[\d.]+)?\}[^{}]+", row[9])
        if not anchor:
            raise ValueError("Rebuild dual-zone ASS from cues without manual overrides")
        align, x, y = int(anchor[1]), Decimal(anchor[2]), Decimal(anchor[3])
        if group:
            if row[0].strip() != "Dialogue: 1" or (align, x) != (4, 60) or not 0 < y < 960:
                raise ValueError("Expected upper-left ingredients at x=60")
        elif (row[0].strip() != "Dialogue: 0" or row[3].strip() != "Default"
              or (align, x, y) != (5, 540, 1388)):
            raise ValueError("Expected lower narration at (540,1388)")


def ass_events(path, ingredients=None):
    check_layout(path)
    events = []
    for line in path.read_text(encoding="utf-8-sig").splitlines():
        if not line.startswith("Dialogue:"):
            continue
        fields = line.split(",", 9)
        if len(fields) != 10:
            raise ValueError("Malformed ASS Dialogue")
        is_list = fields[3].strip() == "Ingredients"
        if is_list and (fields[0].strip() != "Dialogue: 1" or not re.match(
                r"^\{\\an4\\pos\([\d.]+,[\d.]+\)", fields[9])):
            raise ValueError("Ingredients must use left alignment on layer 1")
        if ingredients is not None and is_list != ingredients:
            continue
        start, end = map(parse_time, fields[1:3])
        caption = re.sub(r"\{[^}]*\}", "", fields[9]).replace(r"\N", "\n").strip()
        if end <= start or not caption:
            raise ValueError("Empty or nonpositive ASS event")
        if format_grams(caption) != caption:
            raise ValueError(f"Use compact gram quantities like 15g at {fields[1]}")
        events.append((start, end, caption))
    if not events and ingredients is not True:
        raise ValueError("ASS contains no dialogue")
    return sorted(events)


def frame_times(path):
    command = ["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_frames",
               "-show_entries", "stream=time_base,width,height:frame=best_effort_timestamp",
               "-of", "json", str(path)]
    info = json.loads(subprocess.check_output(command))
    stream = info["streams"][0]
    scale = Fraction(stream["time_base"]) * 1000
    pts = [int(row["best_effort_timestamp"]) for row in info["frames"]]
    if not pts or any(b <= a for a, b in zip(pts, pts[1:])):
        raise ValueError("Missing or non-increasing frame timestamps")
    return [(t - pts[0]) * scale for t in pts], (stream["width"], stream["height"])


@contextmanager
def decoder(path, filters, cwd):
    command = ["ffmpeg", "-nostdin", "-v", "error", "-xerror", "-i", str(path.resolve()),
               "-map", "0:v:0", "-vf", filters, "-fps_mode", "passthrough", "-f", "rawvideo",
               "-pix_fmt", "gray", "-"]
    with subprocess.Popen(command, cwd=cwd, stdout=subprocess.PIPE) as proc:
        try:
            yield proc.stdout
            if proc.stdout.read(1) or proc.wait():
                raise ValueError("Unexpected extra frames or decoder failure")
        finally:
            if proc.poll() is None:
                proc.kill()


def file_digest(path):
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def verify(args, report):
    times, dimensions = frame_times(args.final)
    clean_times, _ = frame_times(args.clean)
    if times != clean_times or dimensions != (1080, 1920):
        raise ValueError("Require aligned presentation times and a 1080x1920 final video")
    groups = ass_events(args.ass, ingredients=True)
    speech = ass_events(args.ass, ingredients=False)
    band = args.band or ((0, 1250, 1079, 1530) if groups else (1, 282, 1078, 559))
    if groups:
        upper = args.ingredients_band
        if not (band[0] <= 540 <= band[2] and 960 <= band[1] <= 1388 <= band[3]
                and upper[0] <= 60 <= upper[2] and upper[3] < 960):
            raise ValueError("Review bands must contain the correct dual-zone anchors")
        if upper[3] >= band[1]:
            raise ValueError("Use separate pixel bands for ingredients and narration")
        if any(a[1] > b[0] for a, b in zip(groups, groups[1:])):
            raise ValueError("Overlapping ingredient lists")
    check_band(args, report, times, speech, band)
    if groups:
        track = dict(covered_frames=0, blank_frames=0, overlap_frames=0, mismatch_frames=0)
        report["ingredients"] = track
        check_band(args, track, times, groups, upper, sparse=True)
        report["pass"] = report["pass"] and track["pass"]
    if report["pass"]:
        report.update(video_sha256=file_digest(args.final), ass_sha256=file_digest(args.ass))


def check_band(args, report, times, events, band, sparse=False):
    import numpy as np

    x0, y0, x1, y1 = band
    if not (0 <= x0 <= x1 < 1080 and 0 <= y0 <= y1 < 1920):
        raise ValueError("Band must be inside the final frame (inclusive coordinates)")
    w, h = x1 - x0 + 1, y1 - y0 + 1
    crop = f"extractplanes=y,crop={w}:{h}:{x0}:{y0}"
    base = "setpts=PTS-STARTPTS,scale=1080:1920:flags=lanczos,setsar=1,format=yuv420p,"
    report["timeline_continuous"] = events[0][0] == 0 and all(
        left[1] == right[0] for left, right in zip(events, events[1:]))
    starts = sorted(a for a, _, _ in events)
    ends = sorted(b for _, b, _ in events)
    report["total_frames"] = len(times)
    expected_frames = 0
    if sparse and any(bisect_left(times, b) == bisect_left(times, a) for a, b, _ in events):
        raise ValueError("Ingredient interval contains no displayed frame")
    with tempfile.TemporaryDirectory() as scratch, ExitStack() as stack:
        shutil.copyfile(args.ass, Path(scratch) / "captions.ass")
        readers = [stack.enter_context(decoder(path, filters, scratch)) for path, filters in
                   [(args.clean, base + crop), (args.clean, base + "ass=captions.ass," + crop),
                    (args.final, "format=yuv420p," + crop)]]
        for t in times:
            images = [np.frombuffer(r.read(w * h), np.uint8).astype(np.int16) for r in readers]
            if any(len(arr) != w * h for arr in images):
                raise ValueError("Short frame from decoder")
            clean, expected, final = images
            active = bisect_right(starts, t) - bisect_right(ends, t)
            # Use high-contrast glyph pixels to distinguish lettering from codec noise.
            ink = np.abs(expected - clean) > 35
            observed = np.abs(final - clean) > 35
            residual = np.abs(final - expected)
            evidence = int(ink.sum())
            extra = int(((~ink) & observed & (residual > 45)).sum())
            if sparse and active == 0:
                if evidence or extra > 24:
                    report["mismatch_frames"] += 1
                continue
            expected_frames += 1
            if active > 1:
                report["overlap_frames"] += 1
            elif active == 0 or evidence < 8 or int((observed & ink).sum()) < evidence * 0.10:
                report["blank_frames"] += 1
            elif (residual[ink] < 30).mean() < 0.88:
                report["mismatch_frames"] += 1
            elif extra > max(24, evidence * 0.04):
                report["overlap_frames"] += 1
            else:
                report["covered_frames"] += 1
    report["expected_frames"] = expected_frames
    report["pass"] = ((sparse or report["timeline_continuous"])
                      and report["covered_frames"] == expected_frames
                      and not report["mismatch_frames"])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    make = sub.add_parser("build", help="Write ASS, narration SRT and optional ingredients.srt")
    make.add_argument("cues", type=Path, help="JSON array or an object with a cues array")
    make.add_argument("--video-duration", "--duration", help="Seconds; overrides JSON video_duration or final end")
    make.add_argument("--out-dir", "--output-dir", type=Path, default=Path("."))
    check = sub.add_parser("verify", help="Check actual frame PTS and compare decoded glyphs (NumPy and FFmpeg)")
    for name in ("clean", "final", "ass"):
        check.add_argument(name, type=Path)
    check.add_argument("--band", type=int, nargs=4, metavar=("X0", "Y0", "X1", "Y1"),
                       help="Narration band in inclusive final-frame coordinates")
    check.add_argument("--ingredients-band", type=int, nargs=4, default=(0, 0, 1079, 959),
                       help="Upper-left list band, inclusive X0 Y0 X1 Y1")
    args = parser.parse_args()
    if args.command == "build":
        try:
            build(args)
        except (OSError, ValueError) as exc:
            parser.exit(1, f"{exc}\n")
        return 0
    report = dict(total_frames=0, covered_frames=0, blank_frames=0, overlap_frames=0, mismatch_frames=0)
    report["pass"] = False
    try:
        verify(args, report)
    except (OSError, ValueError, ImportError, IndexError, KeyError, subprocess.SubprocessError) as exc:
        report["error"] = str(exc)
    print(json.dumps(report))
    return int(not report["pass"])


if __name__ == "__main__":
    sys.exit(main())
