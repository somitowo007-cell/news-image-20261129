#!/usr/bin/env python3
"""news-image-20261129 entry program.

Decodes the bundled image.b64 (base64-encoded PNG sitting next to this
script) and writes the raw PNG bytes to the output path.

Output path resolution:
  1. OUTPUT_PATH environment variable, if set
  2. MAKEFUN_OUTPUT_DIR environment variable + "/entry.png", if set
  3. /output/entry.png

Standard library only, no network access. The output is deterministic:
the same image.b64 always produces byte-identical output.
"""

import base64
import binascii
import os
import sys
import tempfile


PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"
PNG_MAGIC = PNG_SIGNATURE[:4]


def resolve_output_path():
    output_path = os.environ.get("OUTPUT_PATH")
    if output_path:
        return output_path
    output_dir = os.environ.get("MAKEFUN_OUTPUT_DIR")
    if output_dir:
        return os.path.join(output_dir, "entry.png")
    return "/output/entry.png"


def load_image_bytes(script_dir):
    b64_path = os.path.join(script_dir, "image.b64")
    try:
        with open(b64_path, "rb") as f:
            encoded = f.read()
    except OSError as exc:
        raise SystemExit(f"error: cannot read {b64_path}: {exc}")
    if not encoded.strip():
        raise SystemExit(f"error: {b64_path} is empty")
    try:
        decoded = base64.b64decode(encoded.strip(), validate=True)
    except (binascii.Error, ValueError) as exc:
        raise SystemExit(
            f"error: image.b64 ({len(encoded)} bytes) is not valid base64: {exc}"
        )
    if len(decoded) < len(PNG_SIGNATURE) + 8:
        raise SystemExit(
            f"error: decoded data too short to be a PNG ({len(decoded)} bytes)"
        )
    if not decoded.startswith(PNG_SIGNATURE):
        raise SystemExit(
            "error: decoded data is not a PNG (bad 8-byte signature; "
            f"starts with {decoded[:4]!r}, expected {PNG_MAGIC!r})"
        )
    if decoded[12:16] != b"IHDR":
        raise SystemExit("error: PNG is missing its IHDR chunk (corrupt file)")
    return decoded


def write_atomically(path, data):
    parent = os.path.dirname(os.path.abspath(path))
    os.makedirs(parent, exist_ok=True)
    fd, tmp_path = tempfile.mkstemp(dir=parent, prefix=".entry-", suffix=".tmp")
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(data)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp_path, path)
    except BaseException:
        try:
            os.unlink(tmp_path)
        except OSError:
            pass
        raise


def main():
    script_dir = os.path.dirname(os.path.abspath(__file__))
    image_bytes = load_image_bytes(script_dir)
    output_path = resolve_output_path()
    try:
        write_atomically(output_path, image_bytes)
    except OSError as exc:
        print(f"error: cannot write output to {output_path}: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
