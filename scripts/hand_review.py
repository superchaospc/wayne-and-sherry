"""Make a local contact sheet for the agent to review before selecting a voice."""
import argparse
import math
from pathlib import Path
import subprocess


def sample(source, output):
    seconds = float(subprocess.check_output([
        "ffprobe", "-v", "error", "-show_entries", "format=duration",
        "-of", "csv=p=0", str(source.resolve())], text=True))
    if not math.isfinite(seconds) or seconds <= 0:
        raise ValueError("Expected a video with a known duration")
    output.parent.mkdir(parents=True, exist_ok=True)
    filters = (f"setpts=PTS-STARTPTS,fps=9/{seconds},"
               "scale=400:600:force_original_aspect_ratio=decrease,"
               "pad=400:600:(ow-iw)/2:(oh-ih)/2,tile=3x3:padding=4")
    subprocess.run(["ffmpeg", "-v", "error", "-nostdin", "-n", "-i", str(source.resolve()),
                    "-map", "0:v:0", "-vf", filters, "-frames:v", "1", "-q:v", "2",
                    "-update", "1", str(output.resolve())], check=True)
    if not output.is_file() or not output.stat().st_size:
        raise ValueError("No preview frames found")
    print("Approximate frame times in seconds:", [round((i + .5) * seconds / 9, 2) for i in range(9)])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    sample(args.source, args.output)
