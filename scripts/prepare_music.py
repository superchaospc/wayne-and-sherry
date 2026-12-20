"""Prepare the private Wayne & Sherry music bed at the locked edit length."""
import argparse
import hashlib
import math
from pathlib import Path
import subprocess

MASTER = "~/Music/Wayne Cooking/Wok and Roll.mp3"
SHA256 = "755499316e1c13d470668567e97bd142bce8278736bc02e1f1498d7d080e4048"
RATE = 48000
PERIOD = 80 * RATE  # 32 bars in 4/4 at 96 BPM


def filters(seconds):
    if not math.isfinite(seconds) or seconds <= 0:
        raise ValueError("Expected a positive duration in seconds")
    count = round(seconds * RATE)
    if count < 2:
        raise ValueError("Edit too short")
    fade = min(round(0.65 * RATE), count // 2)
    # Skip 20 ms of MP3 lead-in and exclude encoder padding on every repeat.
    # Soften only the final 12 ms of the loop, before the next bass attack.
    return ",".join([
        f"atrim=start_sample=960:end_sample={960 + PERIOD}", "asetpts=PTS-STARTPTS",
        f"afade=t=out:ss={PERIOD - 576}:ns=576",
        f"aloop=loop=-1:size={PERIOD}", f"atrim=end_sample={count}",
        f"afade=t=out:ss={count - fade}:ns={fade}", "volume=-16dB",
    ])


def prepare(seconds, output):
    chain = filters(seconds)
    source = Path(MASTER).expanduser()
    if not source.is_file() or hashlib.sha256(source.read_bytes()).hexdigest() != SHA256:
        raise SystemExit(f"Restore the verified private master at {source} before mixing")
    subprocess.run(["ffmpeg", "-v", "error", "-nostdin", "-n", "-i", str(source),
                    "-af", chain, "-ar", str(RATE), "-ac", "2", "-c:a", "pcm_f32le",
                    "-f", "wav", str(output)], check=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("seconds", type=float)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    prepare(args.seconds, args.output)
