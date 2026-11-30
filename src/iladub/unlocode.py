"""UN/LOCODE reference lookup (spec 2026-11-30-implicit-entity-resolver § 7, § 14).

Justified PROCEDURAL (CLAUDE.md §8): the decision is *exact membership in external data that is
not RDF evidence* (a third-party CSV fetched locally, never committed). It is irreducible to
AXIOM because there is no evidence graph to query, and to NEURAL because the answer is on the
page of the list, not a reading judgement. No tuned constant: matching is casefolded exact
equality; the sibling country is a set intersection that must hold exactly one element."""
from __future__ import annotations

import csv
import hashlib
from collections import defaultdict
from pathlib import Path
from typing import Sequence

REFERENCE_PATH = Path("reference/unlocode/code-list.csv")
#: The one snapshot O2 may read (spec § 13; global-constraints "Reference posture"). The fetch
#: script verifies the bytes it downloads against this; `SeaportReference.load` re-verifies the
#: bytes it reads, so a file edited or replaced after the fetch is refused, never silently read.
PINNED_SHA256 = "1dc3bf5baf762ae644ec4247fefcb58f92cb1720fa84170417d71598b77843f0"


class ReferenceIntegrityError(ValueError):
    """The reference file's sha256 is not the one the caller pinned."""


def row_iri(country: str, location: str) -> str:
    """Minted in our own urn:iladub: space; UNECE publishes no IRIs (§ Source ownership)."""
    return f"urn:iladub:unlocode:{country}{location}"


class SeaportReference:
    def __init__(self, sha256: str, index: dict[str, frozenset[tuple[str, str]]]):
        self.sha256 = sha256
        self._index = index

    @classmethod
    def load(cls, path: Path | str, *, expected_sha256: str = PINNED_SHA256) -> "SeaportReference":
        """Read the code list at `path`, refusing it unless its sha256 is `expected_sha256`.

        The default is the production pin, so every production caller is checked without saying
        so. A test that writes a synthetic CSV passes that file's own digest: the check still
        runs, against a pin the test states, and there is no value that switches it off."""
        path = Path(path)
        if not path.is_file():
            raise FileNotFoundError(path)
        raw = path.read_bytes()
        got = hashlib.sha256(raw).hexdigest()
        if got != expected_sha256:
            raise ReferenceIntegrityError(
                f"{path}: sha256 {got} is not the pinned {expected_sha256}; refetch with "
                f"scripts/fetch_unlocode.py, or pin a new snapshot in a reviewed commit")
        idx: dict[str, set[tuple[str, str]]] = defaultdict(set)
        for row in csv.DictReader(raw.decode("utf-8").splitlines()):
            if not row["Function"].startswith("1") or not row["Location"]:
                continue
            key = (row["Country"], row["Location"])
            for name in (row["Name"], row["NameWoDiacritics"]):
                idx[name.casefold()].add(key)
        return cls(got, {k: frozenset(v) for k, v in idx.items()})

    def port_rows(self, label: str) -> frozenset[tuple[str, str]]:
        return self._index.get(label.casefold(), frozenset())


def resolve_group(ref: SeaportReference, labels: Sequence[str]) -> dict[str, str] | None:
    """§ 14: intersect each member's port countries; exactly one country, and exactly one row
    per member in it, or the whole group is refused (None)."""
    if not labels:
        return None
    rows = {lab: ref.port_rows(lab) for lab in labels}
    if any(not r for r in rows.values()):
        return None
    countries = set.intersection(*({c for c, _ in r} for r in rows.values()))
    if len(countries) != 1:
        return None
    (country,) = countries
    out: dict[str, str] = {}
    for lab, r in rows.items():
        locs = [loc for c, loc in r if c == country]
        if len(locs) != 1:
            return None
        out[lab] = row_iri(country, locs[0])
    return out
