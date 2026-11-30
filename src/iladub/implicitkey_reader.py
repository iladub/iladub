"""The implicit-kind proposer: "what kind of thing are these labels?" — a CLOSED answer, recorded.

§8 CLASSES. The judgement (what kind of thing a column of bare labels names) is NEURAL: BAML's
`ProposeImplicitKind` proposes; the answer is closed to `KINDS`, so the membrane downstream admits
the same class of thing however the model phrases it. Everything in this module is PROCEDURAL and
irreducibly so: a hash lookup, a file read/write, and a membership check against a closed table —
no reading decision is made here, and there is no tuned constant. The honest default on a miss with
no live reader is CANNOT_TELL (no claim), never a guess.

THE KEY IS THE QUESTION: sha256 of `"split_key\\n" + labels + "\\n--\\n" + headers`, one per line.
Recordings live in `readings/split_key/<key>.json` ({kind, confidence, rationale}).
"""
from __future__ import annotations

import hashlib
import importlib.util
import json
import os
import pathlib
from dataclasses import dataclass
from typing import Protocol, Sequence

KINDS = frozenset({"SEAPORT", "CANNOT_TELL"})

# The closed table from a recognised kind to the key label it implies. CANNOT_TELL has no entry.
KEY_LABEL_OF_KIND = {"SEAPORT": "port"}

READINGS_DIR = pathlib.Path(__file__).resolve().parents[2] / "readings" / "split_key"


def question_key(labels: Sequence[str], headers: Sequence[str]) -> str:
    """PROCEDURAL — sha256 of `"split_key\\n" + labels + "\\n--\\n" + headers` (newline-joined)."""
    return hashlib.sha256(
        ("split_key\n" + "\n".join(labels) + "\n--\n" + "\n".join(headers)).encode("utf-8")
    ).hexdigest()


def _checked(kind: str, confidence, rationale) -> tuple[str, float, str]:
    """PROCEDURAL — membership in the closed `KINDS`; anything else raises."""
    if kind not in KINDS:
        raise ValueError(f"implicit kind {kind!r} is outside the closed set {sorted(KINDS)}")
    return (kind, float(confidence), str(rationale))


class ImplicitKindProposer(Protocol):
    def propose_kind(self, labels: Sequence[str], headers: Sequence[str]
                     ) -> tuple[str, float, str]: ...


class FakeImplicitKindProposer:
    """Test double: always answers `kind` (validated against `KINDS`)."""

    def __init__(self, kind: str, confidence: float = 1.0, rationale: str = "fake"):
        self._answer = _checked(kind, confidence, rationale)

    def propose_kind(self, labels, headers):
        return self._answer


def baml_implicit_kind_available() -> bool:
    """PROCEDURAL — an environment gate: live only under `BAML_LIVE=1` with a generated client."""
    return (os.environ.get("BAML_LIVE") == "1"
            and importlib.util.find_spec("baml_client") is not None)


class BamlImplicitKindProposer:
    """The live proposer: `ProposeImplicitKind` on the `Claude` client. NEURAL — the model
    proposes. A null `kind` is CANNOT_TELL."""

    def propose_kind(self, labels, headers):
        from baml_client import sync_client
        r = sync_client.b.ProposeImplicitKind(list(labels), list(headers))
        kind = r.kind.value if r.kind is not None else "CANNOT_TELL"
        return _checked(kind, r.score, r.rationale)


@dataclass
class RecordedImplicitKindProposer:
    """Replays a recorded answer; on a miss asks `live` (if any) and — only when
    `ILADUB_RECORD_READINGS=1` — writes it down. No recording and no live → CANNOT_TELL.
    PROCEDURAL — a lookup; the answer it replays was the proposer's.

    `directory` defaults to the module's `READINGS_DIR` AT CALL TIME (patchable by tests)."""
    live: "ImplicitKindProposer | None" = None
    directory: "pathlib.Path | None" = None

    def propose_kind(self, labels, headers):
        directory = self.directory if self.directory is not None else READINGS_DIR
        path = directory / f"{question_key(labels, headers)}.json"
        if path.exists():
            d = json.loads(path.read_text(encoding="utf-8"))
            return _checked(d["kind"], d.get("confidence", 0.0), d.get("rationale", ""))
        if self.live is None:
            return ("CANNOT_TELL", 0.0, "no recorded reading and no live proposer")
        kind, conf, why = _checked(*self.live.propose_kind(labels, headers))
        if os.environ.get("ILADUB_RECORD_READINGS") == "1":
            directory.mkdir(parents=True, exist_ok=True)
            path.write_text(json.dumps({"kind": kind, "confidence": conf, "rationale": why},
                                       indent=1, sort_keys=True) + "\n", encoding="utf-8")
        return (kind, conf, why)


def default_proposer() -> RecordedImplicitKindProposer:
    """Recorded first; the live proposer behind it only when `BAML_LIVE=1`. PROCEDURAL wiring."""
    return RecordedImplicitKindProposer(
        live=BamlImplicitKindProposer() if baml_implicit_kind_available() else None)
