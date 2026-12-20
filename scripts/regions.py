"""Pack tracked crops at native scale and restore masked YUV samples, without flipping.

One JSON object per frame. Each item in 'regions' contains source x,y,w,h,
destination u,v, and optionally a mask filename relative to the map. Coordinates
use the original frame orientation. Input and output are raw planar YUV420p.
"""
import argparse
import json
from pathlib import Path
import sys
import numpy as np
from PIL import Image


def planes(data, w, h):
    size = w * h
    raw = np.frombuffer(data, np.uint8)
    return (raw[:size].reshape(h, w), raw[size:size*5//4].reshape(h//2, w//2),
            raw[size*5//4:].reshape(h//2, w//2))


def bounds(rect, size):
    x, y, w, h = rect
    if any(type(n) is not int or n < 0 or n % 2 for n in rect):
        raise ValueError("Use nonnegative even integers for 4:2:0 alignment")
    if not w or not h or x + w > size[0] or y + h > size[1]:
        raise ValueError("Empty or out-of-bounds crop")


def slices(rect, scale):
    x, y, w, h = (n // scale for n in rect)
    return np.s_[y:y+h, x:x+w]


def convert(frame, size, packed_size, regions, root, returned=None):
    src = planes(frame, *size)
    if returned is None:
        data = bytearray([16]) * (packed_size[0]*packed_size[1])
        data.extend(bytearray([128]) * (len(data)//2))
        packed = planes(data, *packed_size)
    else:
        data = bytearray(frame)
        src = planes(data, *size)
        packed = planes(returned, *packed_size)
    used = []
    for region in regions:
        x, y, w, h, u, v = (region[k] for k in ("x", "y", "w", "h", "u", "v"))
        native, crop = (x, y, w, h), (u, v, w, h)
        bounds(native, size)
        bounds(crop, packed_size)
        if any(u < a+c and a < u+w and v < b+d and b < v+h for a,b,c,d in used):
            raise ValueError("Overlapping packed slots")
        used.append(crop)
        if returned is not None:
            if not region.get("mask"):
                raise ValueError("Supply a reviewed mask for every restored crop")
            path = (root / region["mask"]).resolve()
            if not path.is_relative_to(root.resolve()):
                raise ValueError("Mask outside map directory")
            with Image.open(path) as im:
                if im.size != (w, h):
                    raise ValueError("Mask size differs from crop")
                alpha = np.asarray(im.convert("L"), dtype=np.float32) / 255
            chroma = alpha.reshape(h//2, 2, w//2, 2).mean(axis=(1, 3))
        for i, scale in enumerate((1, 2, 2)):
            a = src[i][slices(native, scale)]
            b = packed[i][slices(crop, scale)]
            if returned is None:
                b[:] = a
            else:
                m = alpha if i == 0 else chroma
                a[:] = np.rint(a * (1-m) + b * m).clip(0, 255)
    return data


def process(args):
    size, packed = args.size, args.packed
    for w,h in (size, packed):
        bounds((0, 0, w, h), (w, h))
    stream = sys.stdin.buffer
    rows = args.map.read_text(encoding="utf-8").splitlines()
    if not rows:
        raise ValueError("Empty region map")
    for i, line in enumerate(rows):
        row = json.loads(line)
        if row["frame"] != i:
            raise ValueError(f"Expected consecutive frame {i}")
        frame = stream.read(size[0]*size[1]*3//2)
        patch = args.restore.read(packed[0]*packed[1]*3//2) if args.restore else None
        try:
            data = convert(frame, size, packed, row["regions"], args.map.parent, patch)
        except (KeyError, ValueError, OSError) as e:
            raise ValueError(f"Invalid frame {i}: {e}") from e
        sys.stdout.buffer.write(data)
    if stream.read(1) or (args.restore and args.restore.read(1)):
        raise ValueError("Frame count exceeds region map")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("map", type=Path)
    parser.add_argument("--size", nargs=2, type=int, default=[1080,1920])
    parser.add_argument("--packed", nargs=2, type=int, default=[1080,352])
    parser.add_argument("--restore", type=argparse.FileType("rb"), help="Raw YUV420p HitPaw output")
    process(parser.parse_args())
