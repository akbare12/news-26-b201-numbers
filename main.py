#!/usr/bin/env python3
"""Copy the pre-rendered entry image to the grader output directory.

Stdlib only: the grader image has no third-party packages installed.
The image itself is rendered at build time by gen.py (PIL) and committed
as entry.png next to this file.
"""
import os
import shutil


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    src = os.path.join(here, "entry.png")
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "out")
    os.makedirs(out_dir, exist_ok=True)
    dst = os.path.join(out_dir, "entry.png")
    shutil.copyfile(src, dst)  # plain copy: output stays mode 0644
    os.chmod(dst, 0o644)


if __name__ == "__main__":
    main()
