#!/usr/bin/env python3
"""Rebuild the saved ANSI logo; requires Python 3 and ImageMagick 7."""
import argparse
import hashlib
from pathlib import Path
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
PALETTE = [(213, 0, 0), (248, 247, 242), (8, 8, 9),
           (205, 151, 108), (127, 73, 43), (235, 194, 157)]


def build(source, magick):
    result = subprocess.run(
        [magick, str(source), "-crop", "330x240+0+50", "+repage",
         "-resize", "36x28!", "-depth", "8", "rgb:-"],
        capture_output=True, check=True, timeout=15)
    raw = result.stdout
    if len(raw) != 36 * 28 * 3:
        raise ValueError("Expected one RGB image containing 36x28 pixels.")
    pixels = [
        min(PALETTE, key=lambda c: sum((a-b)**2 for a, b in zip(raw[i:i+3], c)))
        for i in range(0, len(raw), 3)
    ]

    def sgr(rgb, background=False):
        return "\x1b[" + ("48" if background else "38") + ";2;" + ";".join(map(str, rgb)) + "m"

    lines = [
        "".join(sgr(pixels[y*36+x]) + sgr(pixels[(y+1)*36+x], True) + "▀"
                for x in range(36)) + "\x1b[0m"
        for y in range(0, 28, 2)
    ]
    return ("\n".join(lines) + "\n").encode("utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=ROOT/"config/fastfetch/arzi.png")
    parser.add_argument("--output", type=Path, default=ROOT/"config/fastfetch/arzi-blocks.ansi")
    parser.add_argument("--check", action="store_true", help="Compare only; do not modify any file")
    args = parser.parse_args()
    magick = shutil.which("magick")
    if not magick:
        parser.error("ImageMagick 7 executable 'magick' is required.")
    image = build(args.source, magick)
    if args.check:
        if args.output.read_bytes() != image:
            print("Saved ANSI logo differs from rebuilt output.", file=sys.stderr)
            return 1
        print("ANSI logo matches: " + hashlib.sha256(image).hexdigest())
    else:
        args.output.write_bytes(image)
        print("Wrote " + str(args.output))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
