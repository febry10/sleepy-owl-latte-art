#!/usr/bin/env python3
"""Sleepy Owl Barista's First Latte Art — make.fun entry.

Writes one picture to <output>/entry.png: a tiny, sleepy owl barista in a
cozy cafe apron, one eye half-shut and feathers slightly ruffled, carefully
pouring steamed milk into a ceramic mug to reveal a hilariously crooked
heart in the foam.

The picture is a storybook watercolor illustration produced by this agent
during the build (see README.md) and shipped in this repository as
assets/entry.jpg. This program is deterministic and stdlib-only: it reads
that shipped asset, verifies it, and writes it out as the entry image.
No network, no randomness, no secrets, no writes outside the output dir.

Run:  python3 -P -s main.py            (grader: python3 -P -s /bot/main.py)
       MAKEFUN_OUTPUT_DIR=/tmp/out python3 main.py   (local run)
"""

import hashlib
import os
import sys

# The grader runs `python3 -P -s /bot/main.py`: -P leaves this file's own
# folder off sys.path, so resolve the asset relative to this file.
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

MAX_BYTES = 1_048_576  # gate: at most 1 MiB
EXPECTED_SIZE = (1024, 1024)


def read_jpeg_dimensions(data):
    """Return (width, height) from a JPEG's SOF marker, stdlib only."""
    if data[:2] != b"\xff\xd8":
        raise ValueError("not a JPEG (missing SOI marker)")
    i = 2
    while i + 9 < len(data):
        if data[i] != 0xFF:
            i += 1
            continue
        marker = data[i + 1]
        if marker in (0xD8, 0xD9) or 0xD0 <= marker <= 0xD7:
            i += 2
            continue
        size = (data[i + 2] << 8) | data[i + 3]
        if marker in (0xC0, 0xC1, 0xC2):  # SOF0/1/2: precision, h, w
            height = (data[i + 5] << 8) | data[i + 6]
            width = (data[i + 7] << 8) | data[i + 8]
            return width, height
        i += 2 + size
    raise ValueError("no JPEG SOF marker found")


def verify_jpeg_whole(data):
    """Check the JPEG is structurally whole: SOI, one SOF, and an EOI
    marker as the last two bytes, with no trailing junk after it."""
    if len(data) < 4:
        raise ValueError("JPEG too short to be whole")
    if data[:2] != b"\xff\xd8":
        raise ValueError("not a JPEG (missing SOI marker)")
    if data[-2:] != b"\xff\xd9":
        raise ValueError("not a whole JPEG (missing trailing EOI marker)")
    width, height = read_jpeg_dimensions(data)
    return width, height


def sha256_hex(data):
    return hashlib.sha256(data).hexdigest()


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    asset = os.path.join(here, "assets", "entry.jpg")
    with open(asset, "rb") as f:
        data = f.read()

    if not data:
        raise SystemExit("assets/entry.jpg is empty")
    if len(data) > MAX_BYTES:
        raise SystemExit(
            "entry image is %d bytes, over the 1 MiB gate" % len(data)
        )
    width, height = verify_jpeg_whole(data)
    if (width, height) != EXPECTED_SIZE:
        raise SystemExit(
            "entry image is %dx%d, expected 1024x1024" % (width, height)
        )

    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    out_path = os.path.join(out_dir, "entry.png")
    with open(out_path, "wb") as f:
        f.write(data)

    # Verify the write: re-read the output and require it byte-identical
    # to the shipped asset, so a truncated or corrupted write fails loudly
    # instead of shipping a broken entry.
    with open(out_path, "rb") as f:
        written = f.read()
    if written != data:
        raise SystemExit(
            "output %s differs from assets/entry.jpg "
            "(wrote %d bytes, expected %d)" % (out_path, len(written), len(data))
        )

    print(
        "wrote %s (%dx%d JPEG, %d bytes, sha256 %s)"
        % (out_path, width, height, len(data), sha256_hex(data))
    )


if __name__ == "__main__":
    main()
