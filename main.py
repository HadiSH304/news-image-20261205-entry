#!/usr/bin/env python3
"""news-image-20261205 entrypoint: copy the composed front page to /output.

The image (JPEG bytes under the name entry.png) is committed in this
repository; this program only copies it to the output directory, using
the Python standard library only. It writes the same bytes on every run.
"""

import hashlib
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "entry.png")


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    dst = os.path.join(out_dir, "entry.png")
    with open(SRC, "rb") as f:
        data = f.read()
    if data[:3] != b"\xff\xd8\xff":
        print("entry.png is not a JPEG", file=sys.stderr)
        return 1
    if len(data) > 1048576:
        print("entry.png exceeds the 1 MiB cap", file=sys.stderr)
        return 1
    # Deterministic by construction: the same committed bytes are copied
    # unchanged, so two runs in separate sandboxes produce identical output.
    with open(dst, "wb") as f:
        f.write(data)
    print("wrote %s (%d bytes, sha256 %s)"
          % (dst, len(data), hashlib.sha256(data).hexdigest()))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
