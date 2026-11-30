#!/usr/bin/env python
"""Fetch the pinned UN/LOCODE code list into reference/unlocode/code-list.csv.

Justified PROCEDURAL (CLAUDE.md §8): network + file I/O + checksum, irreducible to AXIOM or
NEURAL. The list is third-party data fetched locally and never committed (spec
2026-11-30-implicit-entity-resolver § 13-14). A sha256 mismatch means the URL now serves different
bytes: the partial file is deleted and the exit status is non-zero."""
from __future__ import annotations

import hashlib
import sys
import urllib.request
from pathlib import Path

URL = ("https://raw.githubusercontent.com/datasets/un-locode/"
       "0fb7229b64476966c67cb4b90f000d554154591c/data/code-list.csv")
SHA256 = "1dc3bf5baf762ae644ec4247fefcb58f92cb1720fa84170417d71598b77843f0"
DEST = Path(__file__).resolve().parent.parent / "reference" / "unlocode" / "code-list.csv"


def main() -> int:
    DEST.parent.mkdir(parents=True, exist_ok=True)
    with urllib.request.urlopen(URL) as resp:
        DEST.write_bytes(resp.read())
    got = hashlib.sha256(DEST.read_bytes()).hexdigest()
    if got != SHA256:
        DEST.unlink()
        print(f"sha256 mismatch: expected {SHA256}, got {got}; file removed", file=sys.stderr)
        return 1
    print(f"ok {DEST} sha256 {got}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
