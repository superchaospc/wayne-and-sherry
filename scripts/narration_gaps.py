"""Find long pauses between separately placed lines on a clean narration stem."""
import argparse
from array import array
import json
import math
from pathlib import Path
import subprocess
import sys

RATE = 48000


def analyze(samples, rows, review_seconds=1.0, threshold=0.009):
    """Measure stereo frame positions, never interleaved sample offsets."""
    if len(samples) % 2 or not samples:
        raise ValueError("Expected non-empty stereo audio")
    if not isinstance(rows, list) or not rows:
        raise ValueError("Expected a non-empty array of narration placements")
    if not (0 < threshold < 1 and 0 < review_seconds < math.inf):
        raise ValueError("Check amplitude threshold and review duration")
    frames = len(samples) // 2
    starts = [round(float(row["start"]) * RATE) for row in rows]
    stops = starts[1:] + [frames]
    if starts[0] < 0 or any(a >= b for a, b in zip(starts, stops)):
        raise ValueError("Starts must increase strictly within the stem")

    def active(i):
        return max(abs(samples[2*i]), abs(samples[2*i+1])) > threshold

    gaps = []
    previous_end = None
    for index, (row, start, stop) in enumerate(zip(rows, starts, stops)):
        first = next((i for i in range(start, stop) if active(i)), None)
        if first is None:
            raise ValueError(f"No speech detected in placement {index + 1}")
        last = next(i for i in range(stop - 1, first - 1, -1) if active(i))
        if previous_end is not None:
            duration = (first - previous_end) / RATE
            gaps.append(dict(after=rows[index-1].get("id", index),
                             before=row.get("id", index + 1),
                             start=round(previous_end / RATE, 4),
                             end=round(first / RATE, 4),
                             seconds=round(duration, 4),
                             review=duration > review_seconds))
        previous_end = last + 1
    durations = [g["seconds"] for g in gaps]
    return dict(lines=len(rows), review_seconds=review_seconds, threshold=threshold,
                mean_seconds=round(sum(durations)/len(gaps), 4) if gaps else None,
                max_seconds=max(durations, default=None),
                review_count=sum(g["review"] for g in gaps), gaps=gaps)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("voice", help="Full timeline voice stem, without music or effects")
    parser.add_argument("plan", type=Path, help="JSON array of line starts in seconds")
    parser.add_argument("--threshold", type=float, default=0.009)
    parser.add_argument("--review-seconds", type=float, default=1.0)
    args = parser.parse_args()
    try:
        rows = json.loads(args.plan.read_text(encoding="utf-8"))
        data = subprocess.check_output([
            "ffmpeg", "-nostdin", "-v", "error", "-xerror", "-i", args.voice,
            "-map", "0:a:0", "-ac", "2", "-ar", str(RATE), "-f", "f32le", "-"])
        samples = array("f", data)
        if sys.byteorder != "little":
            samples.byteswap()
        report = analyze(samples, rows, args.review_seconds, args.threshold)
    except (KeyError, TypeError, ValueError, OverflowError, OSError, subprocess.CalledProcessError) as exc:
        parser.error(str(exc))
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
