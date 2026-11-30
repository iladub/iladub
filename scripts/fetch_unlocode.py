#!/usr/bin/env python
"""Fetch the pinned UN/LOCODE code list into reference/unlocode/code-list.csv.

Justified PROCEDURAL (CLAUDE.md §8): network + file I/O + checksum, irreducible to AXIOM or
NEURAL. The list is third-party data fetched locally and never committed (spec
2026-11-30-implicit-entity-resolver § 13-14).

The download goes to a temporary file in DEST's directory, is checked against the pin there, and
only a match is renamed onto DEST (an atomic replace on one filesystem). A sha256 mismatch means
the URL now serves different bytes: the temporary file is deleted, DEST — absent or a previous
good snapshot — is left exactly as it was, and the exit status is non-zero.

`SHA256` must equal `iladub.unlocode.PINNED_SHA256` (asserted by tests/test_unlocode.py); it is
restated here so the script runs without the package on the path."""
from __future__ import annotations

import hashlib
import os
import sys
import tempfile
import urllib.request
from pathlib import Path

URL = ("https://raw.githubusercontent.com/datasets/un-locode/"
       "0fb7229b64476966c67cb4b90f000d554154591c/data/code-list.csv")
SHA256 = "1dc3bf5baf762ae644ec4247fefcb58f92cb1720fa84170417d71598b77843f0"
DEST = Path(__file__).resolve().parent.parent / "reference" / "unlocode" / "code-list.csv"
# An operational bound on a stalled connection, not a decision: it decides nothing about the
# data, only how long the script waits before failing loudly instead of hanging.
TIMEOUT_SECONDS = 60


def fetch(url: str, dest: Path, sha256: str, timeout: float = TIMEOUT_SECONDS) -> int:
    dest.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(prefix=dest.name + ".", suffix=".part", dir=dest.parent)
    tmp = Path(tmp_name)
    try:
        with os.fdopen(fd, "wb") as out, urllib.request.urlopen(url, timeout=timeout) as resp:
            out.write(resp.read())
        got = hashlib.sha256(tmp.read_bytes()).hexdigest()
        if got != sha256:
            print(f"sha256 mismatch: expected {sha256}, got {got}; {dest} left unchanged",
                  file=sys.stderr)
            return 1
        os.replace(tmp, dest)
    finally:
        tmp.unlink(missing_ok=True)
    print(f"ok {dest} sha256 {got}")
    return 0


def main() -> int:
    return fetch(URL, DEST, SHA256)


if __name__ == "__main__":
    sys.exit(main())
