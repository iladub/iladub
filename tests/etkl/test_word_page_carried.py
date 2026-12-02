"""A Word built from re-grouped ink keeps the page that ink is on.

Measured 2026-11-30 (reader-panel spec § 13, M7): graincorp-stem's 34 hierarchical-header
`LabelCell`s on pages 1 and 2 carried `tab:onPage 0`, because `Word.page` defaults to 0 and the
two constructors that re-group ink into Words (`rule_aware_lines`, `weld_hrule_boxes`) never
passed it. `cells._cell_from` reads `words[0].page`, so the 0 default reached the graph.
Provenance to the page (CLAUDE.md core principle 6).
"""
from iladub.etkl.geometry import Char, HRule, Line, Word, rule_aware_lines, weld_hrule_boxes


def test_rule_aware_lines_words_carry_the_page():
    chars = [Char(ch, 100 + 4 * i, 104 + 4 * i, 10.0, 18.0) for i, ch in enumerate("Port")]
    chars += [Char(ch, 200 + 4 * i, 204 + 4 * i, 10.0, 18.0) for i, ch in enumerate("Total")]
    lines = rule_aware_lines(chars, [90.0, 150.0, 260.0], page=2)
    words = [w for ln in lines for w in ln.words]
    assert [w.text for w in words] == ["Port", "Total"]
    assert {w.page for w in words} == {2}


def test_weld_keeps_the_page_of_the_words_it_merges():
    a = Line((Word("Time Nom", 160, 220, 110, 118, 1),), 110, 118)
    b = Line((Word("ID", 80, 100, 122, 130, 1), Word("Accepted", 160, 225, 122, 130, 1)), 122, 130)
    hrules = [HRule(105.0, 72.0, 300.0), HRule(140.0, 72.0, 300.0)]
    out = weld_hrule_boxes([a, b], hrules, [72.0, 150.0, 300.0])
    assert len(out) == 1
    assert {w.page for w in out[0].words} == {1}


def test_a_ruled_band_on_a_later_page_keeps_that_page(tmp_path):
    """The compile seam: `_build_ruled_band` re-buckets a ruled band from glyphs and must stamp
    the re-bucketed Words with the page of the band's own words, not 0."""
    import pytest
    pytest.importorskip("reportlab")
    from dataclasses import replace
    from iladub.etkl.bands import detect_bands
    from iladub.etkl.compile import _build_ruled_band
    from iladub.etkl.geometry import (extract_chars, extract_hrules, extract_rules,
                                      extract_words, text_lines)
    from iladub.etkl.segment import segment
    from tests.etkl import fixtures as F

    p = str(tmp_path / "ruled.pdf")
    F.ruled_merged_table_pdf(p)
    # the same page, read as if it were page 1 of a document
    words = [replace(w, page=1) for w in extract_words(p, 0)]
    pr, ph, pc = extract_rules(p, 0), extract_hrules(p, 0), extract_chars(p, 0)
    original = {w.text for w in words}
    built = []
    for band in detect_bands(text_lines(words)):
        for sub in segment(band):
            sr = tuple(r for r in pr if r.top <= sub.bottom and r.bottom >= sub.top)
            if sr:
                sh = tuple(h for h in ph if sub.top <= h.y <= sub.bottom)
                built.append(_build_ruled_band(sub, sr, sh, pc))
    out = [w for b in built for ln in b.lines for w in ln.words]
    assert any(w.text not in original for w in out), "no band was re-bucketed from glyphs"
    assert {w.page for w in out} == {1}
