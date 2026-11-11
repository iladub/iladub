"""The router's two oracles (document-router plan, Task 3). Tests verbatim from the plan."""
import time

from iladub.route.lines import Line
from iladub.route.oracle import (
    BoundaryAnswer,
    DoctypeAnswer,
    check_boundary_local,
    check_boundary_split,
    check_doctype,
)


def _ext(texts, page=1):
    return [Line(page, i, t, 10.0 * i, 10.0 * i + 8, 0.0, 100.0) for i, t in enumerate(texts)]

def test_contract_needs_two_parties_and_one_commitment():
    ext = _ext(["Sellers: A", "Buyers: B", "Sellers shall ship", "x"])
    ok = DoctypeAnswer("CONTRACT", (0, 1), (2,), (), None, None)
    assert check_doctype(ok, ext, set()).admitted
    one_party = DoctypeAnswer("CONTRACT", (0,), (2,), (), None, None)
    assert not check_doctype(one_party, ext, set()).admitted
    same_line_twice = DoctypeAnswer("CONTRACT", (0, 0), (2,), (), None, None)
    assert not check_doctype(same_line_twice, ext, set()).admitted
    no_commitment = DoctypeAnswer("CONTRACT", (0, 1), (), (), None, None)
    assert not check_doctype(no_commitment, ext, set()).admitted

def test_ids_off_the_extent_are_refused():
    ext = _ext(["a", "b", "c"])
    for bad in [(0, 9), (-1, 1)]:
        assert not check_doctype(DoctypeAnswer("CONTRACT", bad, (2,), (), None, None), ext, set()).admitted

def test_other_needs_positive_evidence():
    ext = _ext(["Rules for sampling", "b"])
    assert check_doctype(DoctypeAnswer("OTHER", (), (), (0,), "Sampling rules", None), ext, set()).admitted
    assert not check_doctype(DoctypeAnswer("OTHER", (), (), (), "Sampling rules", None), ext, set()).admitted

def test_admitted_type_must_be_listed():
    ext = _ext(["Rules for sampling"])
    a = DoctypeAnswer("OTHER", (), (), (0,), None, "SamplingRules")
    assert check_doctype(a, ext, {"SamplingRules"}).admitted
    assert not check_doctype(a, ext, set()).admitted

def test_continues_refused_on_first_page():
    page = _ext(["header"])
    a = BoundaryAnswer("CONTINUES", None, (0,))
    assert not check_boundary_local(a, page, first_page=True).admitted
    assert check_boundary_local(a, page, first_page=False).admitted

def test_starts_must_cite_its_start_line():
    page = _ext(["end of A", "TITLE OF B"])
    assert check_boundary_local(BoundaryAnswer("STARTS", 1, (1,)), page, False).admitted
    assert not check_boundary_local(BoundaryAnswer("STARTS", 1, (0,)), page, False).admitted

def test_split_same_kind_needs_a_restart():
    # RULED 2026-11-03 (Task 3 fix round 1): spec § 8 "same type with a restart signal" binds over the plan; disjoint parties no longer admit.
    a, b = _ext(["T", "Sellers: A", "Buyers: B", "shall"]), _ext(["T2", "Sellers: A", "Buyers: B", "shall"], page=2)
    ca = cb = DoctypeAnswer("CONTRACT", (1, 2), (3,), (), None, None)
    assert not check_boundary_split(a, ca, b, cb).admitted            # same parties, no restart
    b_restart = _ext(["T", "Sellers: A", "Buyers: B", "shall"], page=2)
    assert check_boundary_split(a, ca, b_restart, cb).admitted          # restart: same title text
    b_other = _ext(["T2", "Owners: C", "Charterers: D", "shall"], page=2)
    assert not check_boundary_split(a, ca, b_other, cb).admitted        # different parties, no restart

def test_split_refused_when_a_side_is_refused():
    a, b = _ext(["T", "x"]), _ext(["U", "y"], page=2)
    ok = DoctypeAnswer("OTHER", (), (), (0,), "X", None)
    refused = DoctypeAnswer("REFUSES", (), (), (), None, None)
    assert not check_boundary_split(a, ok, b, refused).admitted


# --- beyond the plan's verbatim set: clauses the verbatim tests leave unpinned ---------------

def test_refuses_is_never_admitted():
    ext = _ext(["Sellers: A", "Buyers: B", "shall"])
    assert not check_doctype(DoctypeAnswer("REFUSES", (0, 1), (2,), (0,), None, None), ext, set()).admitted


def test_boundary_ids_in_range_and_not_repeated():
    page = _ext(["a", "b"])
    assert not check_boundary_local(BoundaryAnswer("CONTINUES", None, (5,)), page, False).admitted
    assert not check_boundary_local(BoundaryAnswer("CONTINUES", None, (-1,)), page, False).admitted
    assert not check_boundary_local(BoundaryAnswer("CONTINUES", None, (0, 0)), page, False).admitted
    assert not check_boundary_local(BoundaryAnswer("STARTS", None, (0,)), page, False).admitted
    assert not check_boundary_local(BoundaryAnswer("STARTS", 7, (7,)), page, False).admitted
    assert not check_boundary_local(BoundaryAnswer("REFUSES", None, (0,)), page, False).admitted


def test_split_kinds_differ_is_admitted_and_same_other_is_refused():
    a = _ext(["T", "Sellers: A", "Buyers: B", "shall"])
    b = _ext(["Rules for sampling", "y"], page=2)
    contract = DoctypeAnswer("CONTRACT", (1, 2), (3,), (), None, None)
    other = DoctypeAnswer("OTHER", (), (), (0,), "X", None)
    assert check_boundary_split(a, contract, b, other).admitted
    c = _ext(["Rules for weighing", "z"], page=3)
    assert not check_boundary_split(b, other, c, other).admitted


def test_running_header_is_not_a_restart():
    """A header repeated on every page matches the previous start line, but also another line of the
    previous extent, so it is not a restart signal (Task 3 fix round 1)."""
    hdr = "ACME SA - Contract 7"
    prev = _ext([hdr, "Sellers: ACME SA", "Buyers: Beta Ltd", "Sellers shall ship"]) + [
        Line(2, 0, hdr, 0.0, 8.0, 0.0, 100.0), Line(2, 1, "terms continue", 10.0, 18.0, 0.0, 100.0)]
    nxt = _ext([hdr, "Sellers: ACME SA", "Buyers: Beta Ltd", "Sellers shall ship"], page=3)
    c = DoctypeAnswer("CONTRACT", (1, 2), (3,), (), None, None)
    assert check_doctype(c, prev, set()).admitted and check_doctype(c, nxt, set()).admitted
    assert not check_boundary_split(prev, c, nxt, c).admitted


def test_party_lines_must_differ_in_text():
    ext = _ext(["Sellers: A", "Sellers: A", "Sellers shall ship"])
    assert not check_doctype(DoctypeAnswer("CONTRACT", (0, 1), (2,), (), None, None), ext, set()).admitted


def test_continues_naming_a_start_line_is_refused():
    page = _ext(["a", "b"])
    assert check_boundary_local(BoundaryAnswer("CONTINUES", None, (0,)), page, False).admitted
    assert not check_boundary_local(BoundaryAnswer("CONTINUES", 0, (0,)), page, False).admitted


def test_contract_citing_other_evidence_is_refused():
    ext = _ext(["Sellers: A", "Buyers: B", "Sellers shall ship", "Rules for sampling"])
    assert not check_doctype(DoctypeAnswer("CONTRACT", (0, 1), (2,), (3,), None, None), ext, set()).admitted


def test_other_citing_parties_or_commitments_is_refused():
    ext = _ext(["Sellers: A", "Buyers: B", "Sellers shall ship", "Rules for sampling"])
    assert not check_doctype(DoctypeAnswer("OTHER", (0,), (), (3,), "X", None), ext, set()).admitted
    assert not check_doctype(DoctypeAnswer("OTHER", (), (2,), (3,), "X", None), ext, set()).admitted


def test_running_header_split_at_page_two_is_refused():
    """3 pages, the same header at line 0 of each; a split forced at page 2 leaves page 1 alone as
    the previous extent, so only the header's recurrence on page 3 of the NEXT extent refuses it."""
    hdr = "ACME SA - Contract 7"
    body = [hdr, "Sellers: ACME SA", "Buyers: Beta Ltd", "Sellers shall ship"]
    prev = _ext(body)
    nxt = _ext(body, page=2) + [Line(3, 0, hdr, 0.0, 8.0, 0.0, 100.0),
                                Line(3, 1, "terms continue", 10.0, 18.0, 0.0, 100.0)]
    c = DoctypeAnswer("CONTRACT", (1, 2), (3,), (), None, None)
    assert check_doctype(c, prev, set()).admitted and check_doctype(c, nxt, set()).admitted
    assert not check_boundary_split(prev, c, nxt, c).admitted


# --- size: the oracles' cost follows the extent, not its square (Task 9a) ---------------------------
# A whole synthetic PDF is one extent (gafta-124-1.form-fill.pdf: ~560 lines). Before Task 9a,
# route-checklist.rq's CONTRACT arm enumerated every PAIR of extent lines (rdflib's static join order,
# see the .rq header): MEASURED 2026-11-11 on hand-built extents, 60 lines 6.6 s, 120 lines 25.1 s,
# 240 lines 105.2 s. The bounds below are a regression tripwire, not a decision: 10x the time
# MEASURED after the fix on the same machine (check_doctype, 600 lines: 0.20 s; check_boundary_split,
# 600 + 600 lines, two CONTRACT sides with a restart: 0.66 s). The old query takes minutes at this size.

_SIZE = 600


def _big_contract_extent(page, title):
    texts = [title, "Sellers: ACME SA", "Buyers: Beta Ltd", "Sellers shall ship", "Buyers shall pay"]
    texts += [f"clause {page}.{i}" for i in range(_SIZE - len(texts))]
    return _ext(texts, page=page)


_BIG_CONTRACT = DoctypeAnswer("CONTRACT", (1, 2), (3, 4), (), None, None)


def test_checklist_on_a_600_line_contract_is_fast():
    ext = _big_contract_extent(1, "Contract No 1")
    t0 = time.perf_counter()
    verdict = check_doctype(_BIG_CONTRACT, ext, set())
    elapsed = time.perf_counter() - t0
    assert verdict.admitted
    assert elapsed < 2.0, f"check_doctype took {elapsed:.1f} s on {_SIZE} lines"


def test_split_between_two_600_line_contracts_is_fast():
    prev = _big_contract_extent(1, "Contract No 1")
    restart = _big_contract_extent(2, "Contract No 1")      # the next start line repeats the previous one
    t0 = time.perf_counter()
    verdict = check_boundary_split(prev, _BIG_CONTRACT, restart, _BIG_CONTRACT)
    elapsed = time.perf_counter() - t0
    assert verdict.admitted
    assert elapsed < 7.0, f"check_boundary_split took {elapsed:.1f} s on {_SIZE} + {_SIZE} lines"
