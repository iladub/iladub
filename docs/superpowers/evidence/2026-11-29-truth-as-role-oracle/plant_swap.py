"""5a: does publisher truth dispose of a planted role error? Mutates tab:atColumn / tab:atRow on
the compiled graph (the layer feed.table_records reads) and rescores with iladub.truth.score_table."""
import pathlib, sys, time, json
from rdflib import RDF
root = pathlib.Path.cwd()
sys.path.insert(0, str(root / "scripts"))
from corpus_verdict_snapshot import refused_texts
from iladub.etkl.document import compile_document
from iladub.truth import load_truth, score_table, normalise
from iladub.feed import TAB

pdf = sys.argv[1]
stem = pathlib.Path(pdf).stem
t0 = time.time(); rep = compile_document(pdf); print(f"compiled in {time.time()-t0:.0f}s")
g = rep.graph
d = root / "tests" / "ground-truth" / stem
rows, pages = load_truth(d, "table-1")
ref = refused_texts(rep, pages)
def score(): return score_table(g, rows, pages, ref)
base = score(); print("BASE", json.dumps(base))
truth_vals = {normalise(r.value) for r in rows}
# entry cells on truth pages, grouped
cells = [e for e in g.subjects(RDF.type, TAB.EntryCell)]
def txt(e): return normalise(str(g.value(e, TAB.cellText)))
def on_pages(e):
    return any(int(p) in pages for t in g.subjects(TAB.hasCell, e) for p in g.objects(t, TAB.onPage))
cand = [e for e in cells if txt(e) in truth_vals]; print("cand", len(cand))
by_row, by_col = {}, {}
for e in cand:
    by_row.setdefault(g.value(e, TAB.atRow), []).append(e)
    by_col.setdefault(g.value(e, TAB.atColumn), []).append(e)
def swap(a, b, p):
    va, vb = g.value(a, p), g.value(b, p)
    g.set((a, p, vb)); g.set((b, p, va))
def trial(name, a, b, p):
    swap(a, b, p); s = score(); swap(a, b, p)
    delta = {k: s[k] - base[k] for k in s if s[k] != base[k]}
    print(f"{name}: {txt(a)!r} <-> {txt(b)!r} via {p.split('#')[-1]}  delta={delta}")
    assert score() == base, "restore failed"
pair = lambda groups, same: next((es[i], es[j]) for es in groups.values() for i in range(len(es))
        for j in range(i+1, len(es)) if (txt(es[i]) == txt(es[j])) == same)
print("rows", len(by_row), "cols", len(by_col)); trial("P1 column swap", *pair(by_row, False), TAB.atColumn)
trial("P2 row swap", *pair(by_col, False), TAB.atRow)
try: trial("P3 equal-value control (col)", *pair(by_row, True), TAB.atColumn)
except StopIteration:
    try: trial("P3 equal-value control (row)", *pair(by_col, True), TAB.atRow)
    except StopIteration: print("P3: no equal-value pair on these pages")
