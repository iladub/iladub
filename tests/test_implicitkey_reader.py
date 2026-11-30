"""Task 4 — the implicit-kind proposer: a closed kind, recorded (NEURAL via BAML)."""
import hashlib
import json

import pytest

from iladub import implicitkey_reader as ik

LABELS = ["CBH GERALDTON", "KWINANA"]
HEADERS = ["Port", "Tonnes"]


class _RaisingLive:
    def propose_kind(self, labels, headers):
        raise AssertionError("live must not be called")


class _CountingLive:
    def __init__(self):
        self.calls = 0

    def propose_kind(self, labels, headers):
        self.calls += 1
        return ("SEAPORT", 0.9, "ports")


def _write(d, kind):
    key = ik.question_key(LABELS, HEADERS)
    (d / f"{key}.json").write_text(json.dumps(
        {"kind": kind, "confidence": 0.8, "rationale": "r"}), encoding="utf-8")


def test_question_key_is_literal_split_key_hash():
    want = hashlib.sha256(("split_key\n" + "\n".join(LABELS) + "\n--\n"
                           + "\n".join(HEADERS)).encode("utf-8")).hexdigest()
    assert ik.question_key(LABELS, HEADERS) == want


def test_replay_never_calls_live(tmp_path):
    _write(tmp_path, "SEAPORT")
    p = ik.RecordedImplicitKindProposer(live=_RaisingLive(), directory=tmp_path)
    assert p.propose_kind(LABELS, HEADERS) == ("SEAPORT", 0.8, "r")


def test_miss_without_live_is_cannot_tell(tmp_path):
    p = ik.RecordedImplicitKindProposer(directory=tmp_path)
    assert p.propose_kind(LABELS, HEADERS)[0] == "CANNOT_TELL"


def test_record_only_with_env(tmp_path, monkeypatch):
    live = _CountingLive()
    p = ik.RecordedImplicitKindProposer(live=live, directory=tmp_path)
    monkeypatch.delenv("ILADUB_RECORD_READINGS", raising=False)
    assert p.propose_kind(LABELS, HEADERS)[0] == "SEAPORT"
    assert list(tmp_path.glob("*.json")) == []
    monkeypatch.setenv("ILADUB_RECORD_READINGS", "1")
    p.propose_kind(LABELS, HEADERS)
    assert len(list(tmp_path.glob("*.json"))) == 1
    live2 = ik.RecordedImplicitKindProposer(live=_RaisingLive(), directory=tmp_path)
    assert live2.propose_kind(LABELS, HEADERS)[0] == "SEAPORT"


def test_answer_outside_k_is_rejected(tmp_path):
    _write(tmp_path, "currency")
    p = ik.RecordedImplicitKindProposer(directory=tmp_path)
    with pytest.raises(ValueError):
        p.propose_kind(LABELS, HEADERS)


def test_live_answer_outside_k_is_rejected(tmp_path):
    class Bad:
        def propose_kind(self, labels, headers):
            return ("currency", 0.9, "x")
    p = ik.RecordedImplicitKindProposer(live=Bad(), directory=tmp_path)
    with pytest.raises(ValueError):
        p.propose_kind(LABELS, HEADERS)


def test_fake_and_closed_table():
    assert ik.FakeImplicitKindProposer("SEAPORT").propose_kind(LABELS, HEADERS)[0] == "SEAPORT"
    assert ik.KEY_LABEL_OF_KIND == {"SEAPORT": "port"}
    with pytest.raises(ValueError):
        ik.FakeImplicitKindProposer("currency")
