"""Prepare Sunday Kitchen at its original tempo for a locked Wayne & Sherry edit."""
import argparse
from array import array
import hashlib
import math
from pathlib import Path
import subprocess
import sys

MASTER = "~/Music/Wayne Cooking/Sunday Kitchen.mp3"
SHA256 = "bd5b359bf111c0598b19603d160c8b5ee2d1b0c2e5766d0ceeeb09b42d1cb814"
RATE = 48000
BAR = 240 / 108  # 4/4, seconds
FINAL_BAR = 28  # The last chord rings out from 62.22 s.
CROSSFADE = round(0.057 * RATE)


def samples(seconds):
    if not math.isfinite(seconds) or seconds <= 0:
        raise ValueError("Expected a positive duration in seconds")
    count = round(seconds * RATE)
    if count < 2:
        raise ValueError("Edit too short")
    return count


def arrange(source, count):
    """Work in stereo frames. Extend only the groove, never the quiet outro."""
    # Leave about two seconds for the chord, rounding to a two-bar phrase.
    pairs = max(0, round((count / RATE - FINAL_BAR * BAR - 2) / (2 * BAR)))
    # Repeat bars 3–4 for an odd pair, as in the approved 68.45 s mix.
    # Use up to six four-bar phrases per pass on longer edits.
    sections = []
    if pairs % 2:
        sections.append((4, 2))
    groups = pairs // 2
    while groups:
        bars = min(groups, 6) * 4
        sections.append((4 + bars, bars))
        groups -= bars // 4

    bed = array("f")
    start = 0
    for end_bar, bars in sorted(sections):
        end = round((end_bar * BAR - 0.015) * RATE)
        restart = end - round(bars * BAR * RATE)
        bed.extend(source[2 * start:2 * end])
        for i in range(CROSSFADE):
            angle = math.pi * 0.5 * i / (CROSSFADE - 1)
            a, b = math.cos(angle) ** 1.55, math.sin(angle) ** 1.55
            for ch in (0, 1):
                k = 2 * (i - CROSSFADE) + ch
                bed[k] = bed[k] * a + source[2 * restart + k] * b
        start = restart
    remaining = count - len(bed) // 2
    bed.extend(source[2 * start:2 * (start + remaining)])
    if len(bed) != 2 * count:
        raise ValueError("Decoded master too short for the requested edit")
    fade = min(round(0.51 * RATE), max(2, count // 2))
    for i in range(fade):
        gain = (1 - i / (fade - 1)) ** 1.5
        k = 2 * (count - fade + i)
        bed[k] *= gain
        bed[k + 1] *= gain
    return bed


def prepare(seconds, output):
    count = samples(seconds)
    source = Path(MASTER).expanduser()
    if not source.is_file() or hashlib.sha256(source.read_bytes()).hexdigest() != SHA256:
        raise SystemExit(f"Restore the verified private master at {source} before mixing")
    fmt = "f32le" if sys.byteorder == "little" else "f32be"
    ffmpeg = ["ffmpeg", "-v", "error", "-nostdin", "-n"]
    stereo = ["-ar", str(RATE), "-ac", "2"]
    raw = subprocess.check_output([*ffmpeg, "-i", str(source), *stereo, "-f", fmt, "-"])
    bed = arrange(array("f", raw), count)
    subprocess.run([*ffmpeg, "-f", fmt, *stereo, "-i", "-", "-af", "volume=-16.6dB",
                    "-c:a", "pcm_f32le", "-f", "wav", str(output)], input=bed, check=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("seconds", type=float)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    prepare(args.seconds, args.output)
