"""UN/LOCODE reference (spec 2026-11-30-implicit-entity-resolver § 14). Unit tests use a synthetic
CSV with invented names; the real-snapshot test is corpus-marked and skips when absent."""
import pytest

from iladub.unlocode import REFERENCE_PATH, SeaportReference, resolve_group

HEADER = "Change,Country,Location,Name,NameWoDiacritics,Subdivision,Status,Function,Date,IATA,Coordinates,Remarks"


def _ref(tmp_path, rows):
    p = tmp_path / "c.csv"
    p.write_text(HEADER + "\n" + "\n".join(
        f",{c},{l},{n},{n},,AI,{f},,,," for c, l, n, f in rows) + "\n", encoding="utf-8")
    return SeaportReference.load(p)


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


@pytest.mark.corpus
def test_cbh_ports_resolve_in_pinned_snapshot():
    from pathlib import Path
    path = Path(__file__).resolve().parent.parent / REFERENCE_PATH
    if not path.is_file():
        pytest.skip("UN/LOCODE reference not fetched (scripts/fetch_unlocode.py); corpus not populated")
    ref = SeaportReference.load(path)
    assert ref.sha256 == "1dc3bf5baf762ae644ec4247fefcb58f92cb1720fa84170417d71598b77843f0"
    assert resolve_group(ref, ["GERALDTON", "KWINANA", "ALBANY", "ESPERANCE"]) == {
        "GERALDTON": "urn:iladub:unlocode:AUGET", "KWINANA": "urn:iladub:unlocode:AUKWI",
        "ALBANY": "urn:iladub:unlocode:AUALH", "ESPERANCE": "urn:iladub:unlocode:AUEPR"}
