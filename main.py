"""Entrypoint for news-image-20261204 (account 1, @arminalyunan).

Copies the pre-rendered entry.png (drawn by build.py from fresh code) into
the grader's output directory. Standard library only, no network, deterministic.
"""
import hashlib
import os
import shutil

HERE = os.path.dirname(os.path.abspath(__file__))


def _sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    src = os.path.join(HERE, "entry.png")
    dst = os.path.join(out_dir, "entry.png")
    shutil.copyfile(src, dst)
    assert _sha256(src) == _sha256(dst), "copied entry.png differs from source"


if __name__ == "__main__":
    main()
