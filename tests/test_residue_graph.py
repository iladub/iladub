"""`scripts/residue_graph.py` — the register as a graph. It must read every index row the
integrity test reads, or the graph it draws is missing the rows it cannot parse.

Measured 2026-09-11 before this test existed: the script's index regex required the status word
to be followed directly by ` | `, so the two rows whose status carries a parenthetical qualifier
(`R131 | open (half (a) done)`, `R141 | open (code landed)`) were absent from its `status` dict —
196 rows read where the index has 198. A parked qualifier (spec 2026-09-11 § 3.3) would drop every
parked row from the very graph that decides whether a row may be parked.
"""
from scripts import residue_graph
from tests.test_residue_register_integrity import index_rows


def test_the_graph_reads_every_index_row_the_integrity_test_reads():
    _rows, status, _label, _parked = residue_graph.read_rows()
    expected = {int(rid[1:]): s for rid, s in index_rows().items()}
    assert status == expected, (
        f"the graph and the integrity test disagree about the index: "
        f"missing {sorted(set(expected) - set(status))}, "
        f"extra {sorted(set(status) - set(expected))}, "
        f"differing {[n for n in status if n in expected and status[n] != expected[n]]}")


def test_the_graph_reports_parked_rows_and_the_structural_candidates():
    """Spec § 3.3: a candidate is open, named by no prog:blockedBy, and has no OPEN neighbour.
    Measured 2026-09-11 with every index row read (task 1): 80 candidates; the spec's 78 was
    counted before R131 and R141 were readable. No row is parked on this tree.
    RE-MEASURED 2026-09-11 (the-negative-half): 80 -> 81 — R209 is open, blocks no criterion
    and links only to the closed R179, so it is a candidate by § 3.3's own rule.
    RE-MEASURED 2026-09-11 (etkl-02-r166-first): 81 -> 82 — R210 is open, blocks no criterion and
    links to no row; R166, now named by etkl:02's prog:blockedBy, was not a candidate before or after.
    RE-MEASURED 2026-09-12 (R201/R203, grid donation): 82 -> 84 — R216 and R217 are open, block no
    criterion, and link only to the now-CLOSED R201/R203 that raised them, so both are candidates by
    § 3.3's own rule, exactly as R209 was against the closed R179. MEASURED that the delta is those
    two and nothing else: 84 candidates total, both present, and 82 excluding them — closing R201
    and R203 changed no other row's candidacy (a closed row was never a candidate, and neither was
    anyone's only open neighbour).
    RE-MEASURED 2026-09-12 (R212, the ignored band's carrier): 84 -> 87 — R218, R219 and R220 are
    open, block no criterion, and each has exactly ONE neighbour, the now-CLOSED R212 (R218 and R219
    were raised by R212's spec; R220 by its carrier, the edge coming from R212's own closure text).
    All three are candidates by § 3.3's own rule, exactly as R216/R217 were against the closed
    R201/R203 and R209 against the closed R179. MEASURED that the delta is those three and nothing
    else, by recomputing `candidates` against the HEAD versions of the three register files and
    against this tree: 84 before, 87 after, ADDED = [218, 219, 220], REMOVED = [].
    RE-MEASURED 2026-09-13 (the span the author drew, the plan loop): 87 -> 88 — R221 is open,
    blocks no criterion, and links only to the now-CLOSED R139, the citation-rot row whose class it
    belongs to, so it is a candidate by § 3.3's own rule exactly as R218-R220 were against the
    closed R212 and R216/R217 against the closed R201/R203. MEASURED that the delta is that one row
    and nothing else, by recomputing `candidates` against the HEAD versions of the register files
    and against this tree: 87 before, 88 after, ADDED = [R221], REMOVED = [].
    RE-MEASURED 2026-09-13 (the span the author drew, the EXECUTING loop): 88 -> 93, and the five
    decompose into two kinds. Closing [[R211]] removed the only OPEN neighbour of the three rows it
    RAISED — R213, R214 and R215 each link to R211 and to nothing else open — so all three become
    candidates by § 3.3's own rule without any row being added. R222 and R223 are the other kind: new
    open rows blocking no criterion and linking only to the now-CLOSED R211, exactly as R218-R220
    stood against the closed R212 and R216/R217 against the closed R201/R203. This is the first entry
    here where a CLOSURE, not a raise, is most of the delta. MEASURED and not reasoned, by recomputing
    `candidates` against the HEAD versions of the register files and against this tree: 88 before,
    93 after, ADDED = [213, 214, 215, 222, 223], REMOVED = [].
    RE-MEASURED 2026-09-13, same loop — and the MECHANISM IS NEW TO THIS LIST: 93 -> 92,
    ADDED = [], REMOVED = [213]. No row was raised, closed or parked. An AMENDMENT'S PROSE cited
    [[R157]] while qualifying R213's colour-discriminator claim, and R157 is open, so R213 gained
    an open neighbour and stopped being a candidate (its other links — 172, 176, 211 — are all
    closed, so R157 alone did it). Every prior entry above moved because a STATUS moved; this one
    moved because a row started CITING another row. Worth knowing before reading any delta here as
    progress: an amendment that cites an open row moves this count without changing a single
    status. Measured by recomputing against HEAD (`c1a5484`) and against this tree.
    RE-MEASURED 2026-09-13 by the etkl:04 loop, hours later: 92 -> 91, ADDED = [], REMOVED = [202].
    Again no row was raised, closed or parked. R202's row was amended to record that its two
    unpaired ons regions ARE the datagrid fallback's appended region, and that amendment cites
    [[R224]], which is open — so R202 gained an open neighbour and left the candidate set, exactly
    as R213 did one entry above. **That makes the mechanism the entry above calls "NEW TO THIS LIST"
    a RECURRING class, not a one-off**: two independent movements on the same day, both from an
    amendment's prose rather than from any status. The loop's own new rows [[R224]] and [[R225]]
    add NOTHING to this count — each cites an open row ([[R213]] and [[R224]] respectively), so
    neither is structurally isolated. Measured by recomputing `candidates` against HEAD
    (`580cfcb`) and against this tree.
    RE-MEASURED 2026-09-13 by the [[R224]] repair loop: 91 -> 91, ADDED = [], REMOVED = [] — and
    the STILLNESS IS A CANCELLATION, not an absence of movement, which is why it is recorded at
    all. [[R224]] was CLOSED, and R202's only open neighbour was R224 (that is the entry two above,
    which removed R202 from this set when the citation was authored), so the closure alone would
    have returned R202 to the candidates. It did not, because the same loop raised [[R226]] and
    R226's prose cites [[R202]] — a NEW ROW's prose replacing the open neighbour a STATUS change
    had just taken away. The two entries above show prose moving this count on its own; this one
    shows prose CONCEALING a status move by exactly cancelling it, so a reader must not take an
    unchanged count as evidence that no row changed status. [[R225]] stays out of the set for an
    unrelated reason, checked rather than assumed: it cites [[R44]], which is open. Measured by
    recomputing `candidates` against the pre-edit tree and against this one.
    RE-MEASURED 2026-09-14 by the [[R225]] CLOSING loop: 91 -> 90, ADDED = [], REMOVED = [170] —
    and the notable half is what did NOT move it. That loop closed TWO rows ([[R225]], [[R227]])
    and raised TWO ([[R228]], [[R229]]), and not one of those four status changes altered any
    row's candidacy: every row R225 neighbours still has another open neighbour, R227's only
    neighbour R171 is open, and both new rows cite open rows so neither is structurally isolated.
    The entire delta is [[R170]] leaving the set, and the cause is PROSE: R228's row cites R170
    while recording that O3 — the standing detector for R170's 976 unguarded cells — was AMENDED
    with measured `D1_MOVES` pins rather than loosened to `>=`. R170 was open and isolated (its
    only other neighbour, R165, is closed) and gained an open neighbour by being mentioned. Third
    instance of the mechanism the entries above call recurring — after R213 via R157 and R202 via
    R224 — and the first where a loop's own NEW row de-candidates a row it merely CITED, rather
    than an amendment doing it. **So a closing loop can move this count without closing anything,
    and can close two rows without moving it at all**; read the delta by mechanism, never as
    progress. Measured by recomputing `candidates` against `HEAD~2` (the tree before this loop
    touched the register) and against this one, with the edge direction checked as well: R228's
    row cites R170 and R170's does not cite R228, so the graph's undirected neighbour construction
    is what carries it.
    RE-MEASURED 2026-09-17 by the loop that refused the decoration universe: 90 -> 92,
    ADDED = [242, 243], REMOVED = []. That loop CLOSED one row ([[R238]]) and raised two
    ([[R243]], [[R244]]), and the delta decomposes into the two kinds this list already knows —
    neither of them "progress". [[R243]] is the RAISE kind: new, open, blocking no criterion, and
    linking only to the now-CLOSED R238 that raised it, exactly as R218-R220 stood against the
    closed R212. [[R242]] is the CLOSURE kind and is the one worth reading: it was raised days
    earlier, changed nothing about itself, and entered this set only because its ONLY neighbour
    was R238 — closing R238 removed its last open neighbour. [[R244]] adds nothing despite being
    new, because its prose cites [[R188]], which is open — the same reason R225 stayed out against
    R44. MEASURED and not reasoned, by recomputing `candidates` against the HEAD versions of the
    three register files and against this tree. **The override was CONTROLLED in both directions**,
    and that is new to this list: a first attempt discovered the module's three inputs by
    `isinstance(v, Path)` when they are module-level STRINGS, so it rebound nothing, measured the
    same tree twice and would have reported ADDED = [] as a clean result. A rebinding that matches
    no attribute does not raise — so it must be proved to bite (the count must move) and to
    release (restoring must return the original count) before its delta means anything.
    RE-MEASURED 2026-09-17 by the loop that re-stated R47/R50/R77 (branch
    `section-total-is-in-its-own-band`): 92 -> 90, ADDED = [], REMOVED = [47, 50].
    **A THIRD mechanism, and it is neither of the two above.** That loop CLOSED nothing and
    RAISED nothing — it AMENDED three existing rows and shipped no code. R47 and R50 are open,
    named by no criterion, and had no open neighbour; the amendments cite [[R77]] from R47's row
    and [[R47]] from R50's, and R77 is open, so each gained its FIRST open neighbour and left the
    set. The count therefore moves on a loop that changed no row's STATUS at all — the sharpest
    form yet of this docstring's own warning to read the delta by mechanism and never as progress,
    since here there is no progress to read either way. Controlled in both directions exactly as
    the paragraph above requires: bite True (92 != 90), release True (restoring the three
    module-level strings returns 90).
    RE-MEASURED 2026-09-17 by the NEURAL worker foundation spec loop (branch
    `neural-worker-foundation-spec`): 90 -> 91, ADDED = [248], REMOVED = []. The plain first
    mechanism: R248 was RAISED open, is named by no criterion, and its only link is [[R212]],
    which is closed — so it enters the set on arrival. Controlled: with the two register edits
    stashed the count is 90, restored it is 91.
    RE-MEASURED 2026-09-17 by the review of that spec (branch `neural-worker-spec-review`):
    91 -> 90, ADDED = [], REMOVED = [248]. The prose mechanism: the new row R249 cites [[R248]]
    and R249 is open, so R248 gained its first open neighbour and left the set; R249 itself cites
    the open [[R213]] and never entered it.
    RE-MEASURED 2026-09-17 by the R249 half (b) ruling (branch `r249-half-b-ruled`): 90 -> 92,
    ADDED = [248, 250], REMOVED = []. Both known mechanisms at once. [[R248]] is the CLOSURE kind,
    for the second time: closing [[R249]] removed its only open neighbour, so it re-enters the set it
    left one loop earlier, exactly as [[R242]] did against R238. [[R250]] is the RAISE kind: new,
    open, named by no criterion, and its full row cites only the closed [[R212]] and [[R249]]. Its
    INDEX line also cites the open [[R213]], and that changes nothing, because this graph reads
    links from the full rows and not from the index. Controlled: with the register edits stashed
    the count is 90, restored it is 92.
    RE-MEASURED 2026-09-17 by the R250 measurement (branch `r250-measured`): 92 -> 91,
    ADDED = [], REMOVED = [250]. The prose mechanism, on the row raised one loop earlier: the
    measurement found that [[R213]]'s invisible zeros are 110 of R250's 149 asks, so R213 must ship
    first, and the amendment now cites the open R213. R250 gained its first open neighbour and left
    the set. Controlled: with the register edits stashed the count is 92, restored it is 91."""
    rows, status, _label, parked = residue_graph.read_rows()
    assert parked == set()
    crit = residue_graph.read_criteria()
    front = {r for v in crit.values() for r in v}
    open_ = {n for n, s in status.items() if s == "open"}
    nb = {}
    for a, refs in rows.items():
        for b in refs:
            if b in rows:
                nb.setdefault(a, set()).add(b)
                nb.setdefault(b, set()).add(a)
    expected = sorted(n for n in open_ if n not in front and not (nb.get(n, set()) & open_))
    assert residue_graph.candidates(rows, status, crit) == expected
    # RE-MEASURED 2026-09-18 (R213 executed, PR #265): 91 -> 93. R213 CLOSED, which removes it
    # from `open_` and so leaves [[R250]] and [[R251]] -- both of which named it as their only
    # open neighbour -- structurally parkable. The three rows R213 raised are NOT candidates:
    # R252 <-> R253 and R254 -> R253 link them to each other, which is the point of linking a
    # row to the one that blocks it (the register serves the arc).
    # RE-MEASURED 2026-09-30 (box-split Task 5): 93 -> 90, ADDED = [], REMOVED = [65, 243, 248].
    # The RAISE kind in reverse: R261-R273 are open, named by no criterion, and every one cites an
    # open row, so none enters the set; three of the rows they cite gain their first open
    # neighbour and leave it -- R65 (cited by R265, same `celltype` module), R243 (by R261, the
    # totals family) and R248 (by R263, the same "no oracle disposes the answer" class).
    # Controlled: with the register edits stashed the count is 93, restored it is 90.
    # RE-MEASURED 2026-10-01 (box-split final review fix wave): 90 -> 91, ADDED = [278],
    # REMOVED = []. R275-R280 are open and named by no criterion; five cite an open row, and R278
    # (a stroked title bar re-types a box's title `tab:SectionCaption`) cites none, because no
    # open row shares its subject, so it enters the set. Controlled: the set computed over HEAD's
    # register files is 90, over the staged ones 91.
    # RE-MEASURED 2026-10-01 (R261 Task 7, adjudication and register): 91 -> 93, ADDED = [281, 282],
    # REMOVED = []. Closing R77 removes it from `open_`, but no row had it as an only open
    # neighbour, so nothing re-enters the set through that door (R47, R283 and R261's own row all
    # keep OTHER open neighbours). The delta is the RAISE kind alone: R281 and R282 are open, named
    # by no criterion, and cite no other row, so each enters on arrival; R283 cites the open
    # [[R47]] and stays out. Controlled: the set computed over HEAD's register files is 91, over
    # the staged ones 93.
    # RE-MEASURED 2026-10-05 (R289 typing-not-scope, PR #302): 93 -> 92, ADDED = [], REMOVED =
    # [242]. R289's row now cites [[R242]], whose fused footnote markers are the dirty cells of the
    # one bfs fragment the R289 candidate rule still regresses, so R242 gains its first open
    # neighbour and leaves the set. That link is the point: R242 may block R289's spec. R265 was
    # already out (it cites R65). Controlled: the set computed over main's register files is 93,
    # over the branch's 92.
    # RE-MEASURED 2026-10-05 (R291 closed, R292 raised): 92 -> 93, ADDED = [292], REMOVED = [].
    # R292 (the ruled rebuild fuses across a column gap, ons p7/p8) cites only the now-closed
    # [[R291]]. No open row shares its seam: [[R242]]'s `'2010 2'` keeps its space, so both of its
    # tokens are on the page, and [[R262]] is the `surfaceText` renderer. Closing R291 frees no
    # row, because R265 keeps [[R65]]. Controlled: the set over HEAD's register files is 92, over
    # the edited ones 93.
    # RE-MEASURED 2026-10-05 (R265 closed, same branch): 93 -> 94, ADDED = [65], REMOVED = [].
    # R265 was [[R65]]'s only open neighbour (same `celltype` module, recorded in the 2026-09-30
    # entry above), so closing it returns R65 to the set. Controlled: the set over HEAD's register
    # files is 93, over the edited ones 94.
    # RE-MEASURED 2026-10-05 (R293 closed, branch r293-p6-adopts): 94 -> 95, ADDED = [294],
    # REMOVED = []. R293 was [[R294]]'s only open neighbour (both raised by the same bfs re-read),
    # so closing it makes R294 a candidate. That is a structural fact, not a parking proposal: the
    # maintainer ruled R294 recorded as a defect at bfs's acceptance. Controlled: the set over
    # HEAD's register files is 94, over the edited ones 95.
    # RE-MEASURED 2026-10-07 (R299 raised, PR #316): 95 -> 96, ADDED = [299], REMOVED = []. The
    # RAISE kind: R299 (a heading whose only blank cell sits in a measure column is admitted as a
    # data row) is open, named by no criterion, and its full row cites no other row. Controlled:
    # the set over main's register files is 95, over the branch's 96.
    # RE-MEASURED 2026-10-08 (R301 raised, branch rule-separated-ink): 96 -> 97, ADDED = [301],
    # REMOVED = []. The RAISE kind again: R301 (a rule-separated cell aborts its page instead of
    # escalating) is open, named by no criterion, and its only cited row, [[R73]], is closed.
    # Controlled: `scripts/residue_graph.py --candidates` over main's register files is 96, over
    # the branch's 97.
    # RE-MEASURED 2026-10-08 (R301 closed, R302 raised, R303 raised, branch
    # r301-producer-guard-impl): R301's close removes it (it is no longer open, so no longer a
    # candidate), and R302 and R303 are each open, named by no criterion, and each cites no other
    # row — the RAISE kind twice over. Net: 97 -> 98, ADDED = [302, 303], REMOVED = [301].
    # Controlled: `scripts/residue_graph.py --candidates` over `main`'s register files is 97 (R301
    # still open there), over the branch's 98.
    # RE-MEASURED 2026-10-09 (R303 closed, branch r303-refusal-furnished): R303's close removes it,
    # and nothing is raised. Net: 98 -> 97, ADDED = [], REMOVED = [303]. Controlled:
    # `scripts/residue_graph.py --candidates` over `main`'s register files is 98, over the branch's 97.
    # RE-MEASURED 2026-10-09 (R302 closed, branch r302-grid-idx-pinned): R302's close removes it,
    # and nothing is raised. Net: 97 -> 96, ADDED = [], REMOVED = [302]. Controlled:
    # `scripts/residue_graph.py --candidates` over `main`'s register files is 97, over the branch's 96.
    # RE-MEASURED 2026-10-10 (R300 closed, R304 and R305 raised, branch r300-install-pass1):
    # 96 -> 97, ADDED = [305], REMOVED = []. R300 was never a candidate (it cites [[R298]], open),
    # R304 cites R83, which is open, and R305 cites no row: the RAISE kind. Controlled:
    # `scripts/residue_graph.py --candidates` over `main`'s register files is 96, over the branch's 97.
    # RE-MEASURED 2026-10-10 (R305 closed, branch r305-snapshot-baseline): 97 -> 96, ADDED = [],
    # REMOVED = [305]. Nothing is raised. Controlled: `scripts/residue_graph.py --candidates` over
    # `main`'s register files is 97, over the branch's 96.
    # RE-MEASURED 2026-10-11 (R299 closed, branch r299-row-cannot-relax-itself): 96 -> 95, ADDED = [],
    # REMOVED = [299]. Nothing is raised. Controlled: `scripts/residue_graph.py --candidates` over
    # `main`'s register files is 96, over the branch's 95.
    # RE-MEASURED 2026-10-11, same branch (R306 raised): 95 -> 96, ADDED = [306], REMOVED = []. The
    # RAISE kind: R306 is open, blocks no criterion and links to no row. Controlled: `--candidates`
    # over the previous commit's register files is 95, over this tree's 96, and the diff is R306.
    # RE-MEASURED 2026-10-11 (R307 raised, branch r307-test-time): 96 -> 97, ADDED = [307], REMOVED =
    # []. The RAISE kind: R307 is open, blocks no criterion and links only to the closed R305.
    # Controlled: `--candidates` is 96 before the two register lines and 97 after, last row R307.
    # RE-MEASURED 2026-10-11 (R307 closed, branch r307-measure-ci-durations): 97 -> 96, ADDED = [],
    # REMOVED = [307]. Nothing is raised. Controlled: `scripts/residue_graph.py --candidates` over
    # `main`'s register files is 97, over the branch's 96.
    # RE-MEASURED 2026-10-12 (R308 raised, branch contracts-candidate-measured): 96 -> 95, ADDED = [],
    # REMOVED = [214]. R308 is open and links to the open R166 and R214, so it is no candidate
    # itself and R214 gains an open neighbour. Controlled: `--candidates` is 96 before the two
    # register lines and 95 after, and the diff is R214.
    # RE-MEASURED 2026-10-14 (R315 raised, branch r315-stem-budget): 95 -> 94, ADDED = [],
    # REMOVED = [39]. R315 is open and links to the open R39, so it is no candidate itself and R39
    # gains an open neighbour. Controlled: `--candidates` is 95 before the two register lines and 94
    # after, and the diff is R39.
    # RE-MEASURED 2026-10-14 (R310 + R311 closed, branch role-field-oracle): 94 -> 95, ADDED = [313],
    # REMOVED = []. R313 links only to R311, its one open neighbour until R311 closed. Controlled:
    # `--candidates` over `main`'s register files is 94, over the branch's 95, and the diff is R313.
    # RE-MEASURED 2026-10-15 (R318 closed, branch r318-impl): 95 -> 97, ADDED = [319, 320],
    # REMOVED = []. R319 and R320 were raised by the R318 spec and cite only [[R318]], their one
    # open neighbour until it closed. Controlled: `--candidates` over the register files before the
    # close is 95, after it 97, and the diff is exactly R319 and R320.
    # RE-MEASURED 2026-10-17 (R259 closed; R323, R324, R325 raised, branch r259-firings): 97 -> 100,
    # ADDED = [323, 324, 325], REMOVED = []. The three cite only [[R259]], closed in the same change.
    # Controlled: `--candidates` over `main`'s register files is 97, over the branch's 100.
    # RE-MEASURED 2026-10-20 (R327-R331 raised, branch substrate02-write-gate): 100 -> 101,
    # ADDED = [328], REMOVED = []. R328 (the membrane protecting itself) cites no open row, only
    # criterion substrate:03; R327 is cited by R331, R329 and R330 cite each other, and R331 cites R327,
    # so none of the four is a candidate.
    # Controlled: `--candidates` over `main`'s register files is 100, over the branch's 101.
    # RE-MEASURED 2026-10-26 (R334 closed; R337-R340 raised, branch r334-r336-impl): 101 -> 103,
    # ADDED = [338, 339], REMOVED = []. R338 and R339 cite only [[R334]], closed in the same change;
    # R337 and R340 cite the open R336. Controlled: `--candidates` over the register files before
    # the edit is 101, after it 103, and the diff is exactly R338 and R339.
    # RE-MEASURED 2026-10-29 (R341 closed; R342-R345 raised, branch an-adopted-grid-is-read):
    # 103 -> 107, ADDED = [342, 343, 344, 345], REMOVED = []. Each cites only closed rows (R341,
    # and R334 for R344). Controlled: `--candidates` over HEAD's register files (git archive of
    # 7fada04) is 103, over the branch's 107, and the diff is exactly R342-R345.
    # RE-MEASURED 2026-10-29 (R346-R348 raised, same branch, final-review fix wave): 107 -> 110,
    # ADDED = [346, 347, 348], REMOVED = []. R346 cites only the closed R333 and R341, R347 cites
    # no row, and R348 cites only R341. Controlled: `--candidates` over 8012247's register files is
    # 107, over the branch's 110, and the diff is exactly R346-R348.
    # RE-MEASURED 2026-10-30 (R74 closed; R349 + R350 raised; tab:01 and tab:04 lose their R74 and
    # R77 edges, branch r74-stacked-grids-plan): 110 -> 112, ADDED = [349, 350], REMOVED = []. R349
    # and R350 cite only [[R74]], closed in the same change. R261 links [[R74]] and stays no
    # candidate: its open neighbours R47, R243, R262, R272 and R284-R287 remain. Controlled:
    # `--candidates` over HEAD's register files and manifest (c5f113b) is 110, over the branch's 112,
    # and the diff is exactly R349 and R350.
    # RE-MEASURED 2026-11-30 (R351-R357 raised, branch spec/implicit-entity-resolver): 112 -> 119,
    # ADDED = [351, 352, 353, 354, 355, 356, 357], REMOVED = []. None of the seven is cited by a
    # `prog:blockedBy` or has an open neighbour. Controlled: `--candidates` over main's register files
    # (git archive of be299da7) gives 112, over the branch's 119, and the diff is exactly R351-R357.
    # RE-MEASURED 2026-12-02 (R358-R363 raised, branch spec/reader-panel): 119 -> 125,
    # ADDED = [358, 359, 360, 361, 362, 363], REMOVED = []. None of the six is cited by a
    # `prog:blockedBy` or links to a row. Controlled: `--candidates` over main's register files
    # (git archive of origin/main) gives 119, over the branch's 125, and the diff is exactly R358-R363.
    assert len(expected) == 125
