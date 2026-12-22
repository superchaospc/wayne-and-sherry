"""Render one H.264 delivery from a clean plate, ASS, transparent PNG and mixed audio."""

import argparse
from fractions import Fraction
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

sys.dont_write_bytecode = True
from verify_delivery import duration, inspect_video, probe, stream
from continuous_subtitles import check_layout


def frame_count(path, track):
    if track.get("nb_frames", "").isdigit():
        return int(track["nb_frames"])
    count = subprocess.check_output(["ffprobe", "-v", "error", "-count_frames", "-select_streams", "v:0",
                                    "-show_entries", "stream=nb_read_frames", "-of", "csv=p=0", str(path)])
    return int(count.strip())


def render(args):
    plate, ass, logo, output = [p.resolve() for p in (args.clean, args.ass, args.watermark, args.output)]
    audio = args.audio.resolve() if args.audio else plate
    check_layout(ass)
    if output in (plate, ass, logo, audio) or output.suffix.lower() != ".mp4":
        raise ValueError("Choose a separate MP4 output")
    source = stream(probe(plate), "video")
    source_audio = stream(probe(audio), "audio")
    if not source_audio:
        raise ValueError("Supply the mixed track with --audio or include it in the clean plate")
    mark = stream(probe(logo), "video")
    if mark.get("codec_name") != "png":
        raise ValueError("Expected a PNG watermark")
    w, h = mark["width"], mark["height"]
    x = (1080 - w) // 2 if args.watermark_x is None else args.watermark_x
    y = 1755 - h // 2 if args.watermark_y is None else args.watermark_y
    if not (0 <= x <= 1080 - w and 0 <= y <= 1920 - h):
        raise ValueError("Watermark extends outside the final frame")
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent) as tmp:
        # A simple local ASS name also works for caller paths containing filter metacharacters.
        shutil.copyfile(ass, Path(tmp) / "captions.ass")
        candidate = Path(tmp) / "render.mp4"
        audio_input = ["-i", str(audio)] if args.audio else []
        # Composite at full chroma resolution so odd pixel coordinates remain exact.
        filters = ("[0:v:0]scale=1080:1920:flags=lanczos,setsar=1,format=yuv420p,ass=captions.ass[base];"
                   f"[base][1:v:0]overlay=x={x}:y={y}:format=yuv444:eof_action=repeat,"
                   "format=yuv420p,setparams=range=limited:color_primaries=bt709:color_trc=bt709:colorspace=bt709[v]")
        command = ["ffmpeg", "-nostdin", "-v", "error", "-xerror", "-i", str(plate), "-i", str(logo),
                   *audio_input, "-filter_complex", filters, "-map", "[v]", "-map",
                   "2:a:0" if args.audio else "0:a:0", "-c:a", "copy", "-c:v", "libx264", "-profile:v",
                   "high", "-crf", "16", "-pix_fmt", "yuv420p", "-colorspace", "bt709", "-color_trc",
                   "bt709", "-color_primaries", "bt709", "-color_range", "tv", "-fps_mode", "passthrough",
                   "-movflags", "+faststart", str(candidate)]
        subprocess.run(command, cwd=tmp, check=True)
        video, mixed = inspect_video(candidate)
        if (video["codec_name"], video["profile"], video["pix_fmt"]) != ("h264", "High", "yuv420p"):
            raise ValueError("Unexpected output encoding")
        if (Fraction(video["avg_frame_rate"]) != Fraction(source["avg_frame_rate"])
                or frame_count(candidate, video) != frame_count(plate, source)
                or abs(duration(video) - duration(source)) > Fraction(1, 1000)):
            raise ValueError("Output frame count, frame rate or duration differs from the clean plate")
        if mixed["codec_name"] != source_audio["codec_name"]:
            raise ValueError("Mixed audio codec changed")
        os.replace(candidate, output)
    print(f"Verified {output.name} ({video['avg_frame_rate']} fps, {float(duration(video)):.3f} s)")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("clean", "ass", "watermark", "output"):
        parser.add_argument(name, type=Path)
    parser.add_argument("--audio", type=Path, help="Mixed audio file; default is first audio stream of clean plate")
    parser.add_argument("--watermark-x", type=int, help="Left edge in final pixels (default centered)")
    parser.add_argument("--watermark-y", type=int, help="Top edge in final pixels (default center y=1755)")
    try:
        render(parser.parse_args())
    except (OSError, ValueError, KeyError, subprocess.SubprocessError) as exc:
        parser.exit(1, f"Render failed: {exc}\n")


if __name__ == "__main__":
    main()
