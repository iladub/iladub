"""UN/LOCODE reference (spec 2026-11-30-implicit-entity-resolver § 14). Unit tests use a synthetic
CSV with invented names; the real-snapshot test is corpus-marked and skips when absent."""
import hashlib
import importlib.util
import io
from pathlib import Path

import pytest

from iladub.unlocode import (PINNED_SHA256, REFERENCE_PATH, ReferenceIntegrityError,
                             SeaportReference, resolve_group)

HEADER = "Change,Country,Location,Name,NameWoDiacritics,Subdivision,Status,Function,Date,IATA,Coordinates,Remarks"


def _ref(tmp_path, rows):
    p = tmp_path / "c.csv"
    p.write_text(HEADER + "\n" + "\n".join(
        f",{c},{l},{n},{n},,AI,{f},,,," for c, l, n, f in rows) + "\n", encoding="utf-8")
    # A synthetic file is not the production snapshot, so it is loaded against its own digest.
    return SeaportReference.load(p, expected_sha256=_sha(p))


def _sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


PORT = "1-------"


def test_casefold_exact(tmp_path):
    ref = _ref(tmp_path, [("XA", "FOO", "Foo", PORT), ("XA", "FCR", "Foo Creek", PORT)])
    assert ref.port_rows("FOO") == {("XA", "FOO")}


def test_non_port_function_ignored(tmp_path):
    ref = _ref(tmp_path, [("XA", "FOO", "Foo", "---4----")])
    assert ref.port_rows("Foo") == frozenset()


def test_sibling_country_disambiguates(tmp_path):
    ref = _ref(tmp_path, [("XA", "AAA", "Alpha", PORT), ("XA", "BBB", "Beta", PORT),
                          ("XA", "CCC", "Gamma", PORT), ("XA", "DDD", "Delta", PORT),
                          ("XB", "DDX", "Delta", PORT)])
    assert resolve_group(ref, ["ALPHA", "BETA", "GAMMA", "DELTA"]) == {
        "ALPHA": "urn:iladub:unlocode:XAAAA", "BETA": "urn:iladub:unlocode:XABBB",
        "GAMMA": "urn:iladub:unlocode:XACCC", "DELTA": "urn:iladub:unlocode:XADDD"}


def test_empty_intersection_refuses(tmp_path):
    ref = _ref(tmp_path, [("XA", "AAA", "Alpha", PORT), ("XB", "BBB", "Beta", PORT)])
    assert resolve_group(ref, ["Alpha", "Beta"]) is None


def test_two_country_intersection_refuses(tmp_path):
    ref = _ref(tmp_path, [("XA", "AAA", "Alpha", PORT), ("XB", "AAB", "Alpha", PORT),
                          ("XA", "BBB", "Beta", PORT), ("XB", "BBC", "Beta", PORT)])
    assert resolve_group(ref, ["Alpha", "Beta"]) is None


def test_member_with_two_rows_after_filter_refuses(tmp_path):
    ref = _ref(tmp_path, [("XA", "AAA", "Alpha", PORT), ("XA", "AAB", "Alpha", PORT),
                          ("XA", "BBB", "Beta", PORT)])
    assert resolve_group(ref, ["Alpha", "Beta"]) is None


def test_missing_label_refuses(tmp_path):
    ref = _ref(tmp_path, [("XA", "AAA", "Alpha", PORT)])
    assert resolve_group(ref, ["Alpha", "Nowhere"]) is None


def test_load_absent_raises(tmp_path):
    with pytest.raises(FileNotFoundError):
        SeaportReference.load(tmp_path / "nope.csv")


def test_load_refuses_a_file_that_is_not_the_pinned_snapshot(tmp_path):
    """The production path (no `expected_sha256`) refuses any bytes but the pinned snapshot's."""
    p = tmp_path / "code-list.csv"
    p.write_text(HEADER + "\n,XA,AAA,Alpha,Alpha,,AI,1-------,,,,\n", encoding="utf-8")
    assert _sha(p) != PINNED_SHA256
    with pytest.raises(ReferenceIntegrityError):
        SeaportReference.load(p)


def test_load_refuses_a_file_edited_after_its_pin(tmp_path):
    """A pinned file whose bytes change afterwards is refused, not silently read."""
    p = tmp_path / "code-list.csv"
    p.write_text(HEADER + "\n,XA,AAA,Alpha,Alpha,,AI,1-------,,,,\n", encoding="utf-8")
    pin = _sha(p)
    assert SeaportReference.load(p, expected_sha256=pin).sha256 == pin
    p.write_text(HEADER + "\n,XA,AAA,Alpha,Alpha,,AI,1-------,,,,\n,XA,BBB,Beta,Beta,,AI,1-------,,,,\n",
                 encoding="utf-8")
    with pytest.raises(ReferenceIntegrityError):
        SeaportReference.load(p, expected_sha256=pin)


# --- scripts/fetch_unlocode.py ---------------------------------------------------------

def _fetch_module():
    path = Path(__file__).resolve().parent.parent / "scripts" / "fetch_unlocode.py"
    spec = importlib.util.spec_from_file_location("fetch_unlocode", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class _Resp(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()


def test_fetch_pin_is_the_load_pin():
    assert _fetch_module().SHA256 == PINNED_SHA256


def test_fetch_refuses_wrong_bytes_without_touching_dest(tmp_path, monkeypatch):
    """Wrong bytes never reach DEST: the download goes to a temporary file, is checked, and only
    a match is renamed into place. An existing DEST survives a failed fetch byte for byte, and no
    temporary file is left behind. The request carries a timeout."""
    mod = _fetch_module()
    dest = tmp_path / "unlocode" / "code-list.csv"
    dest.parent.mkdir()
    dest.write_bytes(b"previous good snapshot")
    seen = {}

    def fake_urlopen(url, timeout=None):
        seen["timeout"] = timeout
        return _Resp(b"not the pinned bytes")

    monkeypatch.setattr(mod.urllib.request, "urlopen", fake_urlopen)
    assert mod.fetch(mod.URL, dest, mod.SHA256) == 1
    assert dest.read_bytes() == b"previous good snapshot"
    assert sorted(p.name for p in dest.parent.iterdir()) == ["code-list.csv"]
    assert seen["timeout"] is not None


def test_fetch_installs_matching_bytes(tmp_path, monkeypatch):
    mod = _fetch_module()
    dest = tmp_path / "unlocode" / "code-list.csv"
    data = b"the pinned bytes"
    monkeypatch.setattr(mod.urllib.request, "urlopen", lambda url, timeout=None: _Resp(data))
    assert mod.fetch(mod.URL, dest, hashlib.sha256(data).hexdigest()) == 0
    assert dest.read_bytes() == data
    assert sorted(p.name for p in dest.parent.iterdir()) == ["code-list.csv"]


@pytest.mark.corpus
def test_cbh_ports_resolve_in_pinned_snapshot():
    from pathlib import Path
    path = Path(__file__).resolve().parent.parent / REFERENCE_PATH
    if not path.is_file():
        pytest.skip("UN/LOCODE reference not fetched (scripts/fetch_unlocode.py); corpus not populated")
    ref = SeaportReference.load(path)                  # the production pin, checked by load
    assert ref.sha256 == "1dc3bf5baf762ae644ec4247fefcb58f92cb1720fa84170417d71598b77843f0"
    assert resolve_group(ref, ["GERALDTON", "KWINANA", "ALBANY", "ESPERANCE"]) == {
        "GERALDTON": "urn:iladub:unlocode:AUGET", "KWINANA": "urn:iladub:unlocode:AUKWI",
        "ALBANY": "urn:iladub:unlocode:AUALH", "ESPERANCE": "urn:iladub:unlocode:AUEPR"}
