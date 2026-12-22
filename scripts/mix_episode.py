"""Mix only independent voice takes, one commissioned bed and reviewed action clips."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import subprocess
import tempfile

from narration_gaps import analyze, RATE
from prepare_music import MASTER, prepare, samples

FF = ["ffmpeg", "-nostdin", "-hide_banner", "-xerror"]
PCM = ["-ar", str(RATE), "-ac", "2", "-f", "f32le"]


def audio_hash(path):
    return subprocess.check_output(FF + [
        "-v", "error", "-i", str(path), "-map", "0:a:0", "-c:a", "copy",
        "-f", "hash", "-hash", "sha256", "-"], text=True).strip()


def check_mix(video, receipt, music=MASTER):
    data = json.loads(receipt.read_text(encoding="utf-8"))
    if data["music"] != music or data["gaps"]["review_count"] != 0 or data["gaps"]["lines"] < 3:
        raise ValueError("Music or narration gaps do not match the approved mix")
    if data["aac_sha256"] != audio_hash(video):
        raise ValueError("MP4 audio differs from reviewed mix. Rebuild or restore the approved AAC")
    return {"music": music, "clean_effects": len(data["effects"]),
            "max_pause": data["gaps"]["max_seconds"], "aac_match": True}


def decode(path):
    import numpy as np
    raw = subprocess.check_output(FF + ["-v", "error", "-i", str(path), "-map", "0:a:0", *PCM, "-"])
    a = np.frombuffer(raw, dtype="<f4").reshape(-1, 2)
    if not len(a) or not np.isfinite(a).all():
        raise ValueError(f"Invalid audio in {path}")
    return a


def placement(row, root, frames, *, effect=False):
    path = root / (row["file"] if effect or "file" in row else f"tts/{row['id']}.mp3")
    start = round(float(row["start"]) * RATE)
    if effect:
        if (row.get("solo_clean") is not True or not str(row.get("action", "")).strip()
                or row.get("sha256") != hashlib.sha256(path.read_bytes()).hexdigest()
                or any(word in path.stem.lower() for word in ("instrumental", "no_vocals", "no-vocals"))):
            raise ValueError("Require a solo-reviewed, music-free action clip and matching SHA-256")
    audio = decode(path)
    if start < 0 or start + len(audio) > frames:
        raise ValueError(f"Clip outside edit: {path}")
    if effect and len(audio) == frames:
        raise ValueError("Do not use a full source stem as a kitchen cue")
    return start, audio


def levels(path):
    result = subprocess.run(FF + ["-i", str(path), "-af", "loudnorm=print_format=json",
                                  "-f", "null", "-"], check=True, capture_output=True, text=True)
    m = json.loads(result.stderr[result.stderr.rindex("{"):result.stderr.rindex("}")+1])
    return float(m["input_i"]), float(m["input_tp"])


def mix(work, seconds, output, effects=None, music_gain=0.65):
    import numpy as np
    if not (0 < music_gain <= 1):
        raise ValueError("Select a positive music gain up to 1 or use the no-music work order")
    count = samples(seconds)
    music = json.loads((work/"episode.json").read_text())["music"]
    rows = json.loads((work/"narration-plan.json").read_text())
    if not isinstance(rows, list) or len(rows) < 3:
        raise ValueError("Provide separate narration takes including both closing lines")
    signal = np.zeros((count, 2), dtype="<f4")
    stop = 0
    for row in rows:
        start, take = placement(row, work, count)
        if start < stop:
            raise ValueError("Overlapping narration takes")
        stop = start + len(take)
        signal[start:stop] = take
    gaps = analyze(memoryview(signal).cast("B").cast("f"), rows)
    if gaps["review_count"]:
        times = [f"{gap['start']}-{gap['end']}" for gap in gaps["gaps"] if gap["review"]]
        raise ValueError("Recut or rewrite pauses over 1s: " + ", ".join(times))
    cues = json.loads(effects.read_text()) if effects else []
    if not isinstance(cues, list):
        raise ValueError("Expected a list of reviewed isolated action clips")
    for row in cues:
        start, clip = placement(row, effects.parent, count, effect=True)
        gain = float(row.get("gain", 0.45))
        if not 0 < gain <= 1:
            raise ValueError("Check effect gain")
        signal[start:start+len(clip)] += clip * gain
    output.mkdir(parents=True, exist_ok=True)
    target, receipt = output/"mix.m4a", output/"mix-review.json"
    if target.exists() or receipt.exists():
        raise ValueError("Choose a new revision directory")
    with tempfile.TemporaryDirectory(dir=output) as tmp:
        folder = Path(tmp)
        if music is not None:
            bed = Path(music).expanduser()
            if music == MASTER:
                bed = folder/"music.wav"
                prepare(seconds, bed)
            track = decode(bed)
            if len(track) < count:
                raise ValueError("Prepare the commissioned music for the full edit")
            signal += track[:count] * music_gain
        raw = folder/"raw.wav"
        subprocess.run(FF + ["-v", "error", *PCM, "-i", "-", "-c:a", "pcm_f32le", str(raw)],
                       input=signal.tobytes(), check=True)
        gain = -15.5 - levels(raw)[0]
        if not math.isfinite(gain):
            raise ValueError("Unmeasurable mix")
        aac = folder/"mix.m4a"
        for peak in (0.78, 0.70, 0.62):
            filters = f"volume={gain}dB,alimiter=limit={peak}:level=0:latency=1"
            subprocess.run(FF + ["-v", "error", "-y", "-i", str(raw), "-af", filters,
                                 "-c:a", "aac", "-b:a", "256k", str(aac)], check=True)
            lufs, tp = levels(aac)
            if tp < -1 and -16.5 <= lufs <= -14:
                break
        else:
            raise ValueError(f"Check AAC levels: {lufs} LUFS, {tp} dBTP")
        report = dict(music=music, music_gain=music_gain if music else 0, effects=cues,
                      gaps=gaps, lufs=lufs, true_peak=tp, aac_sha256=audio_hash(aac))
        receipt.write_text(json.dumps(report, ensure_ascii=False, indent=2)+"\n", encoding="utf-8")
        aac.rename(target)
    print(f"{target}: {len(rows)} takes, longest pause {gaps['max_seconds']}s, "
          f"{len(cues)} effects, {lufs} LUFS, {tp} dBTP")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("work", type=Path)
    parser.add_argument("seconds", type=float)
    parser.add_argument("output", type=Path)
    parser.add_argument("--effects", type=Path, help="Reviewed per-action clips JSON, never a whole stem")
    parser.add_argument("--music-gain", type=float, default=0.65)
    args = parser.parse_args()
    try:
        mix(args.work, args.seconds, args.output, args.effects, args.music_gain)
    except (ValueError, KeyError, TypeError, OSError, subprocess.CalledProcessError) as exc:
        parser.error(str(exc))
