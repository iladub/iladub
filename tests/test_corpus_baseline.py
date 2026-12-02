"""R305: the committed corpus baseline is fresh for the tree it sits in.

`tests/corpus-baseline/` is a generated cache of `corpus_verdict_snapshot.snapshot()` over the
eleven documents. CI has no corpus (`corpus/` and `held-out/` are gitignored), so it cannot
regenerate the baseline. What it can prove is that the baseline was regenerated from THESE inputs:
the fingerprint recorded in `inputs.json` must equal the fingerprint of the tree under test.
Byte-equality with what the inputs produce is `corpus_baseline.py verify`'s job, run locally
(spec `docs/superpowers/specs/2026-10-10-r305-corpus-baseline-design.md` § 2.5).
"""
from __future__ import annotations

import json
import subprocess
import tomllib
from importlib import metadata
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
BASELINE = REPO / "tests" / "corpus-baseline"
sys.path.insert(0, str(REPO / "scripts"))
import corpus_baseline  # noqa: E402

PANEL = ["camelot-py==2.2.0", "playa-pdf==1.1.0", "opencv-python-headless==5.0.0.93"]


def test_the_panel_extra_pins_exactly():
    extras = tomllib.loads((REPO / "pyproject.toml").read_text())["project"]["optional-dependencies"]
    assert extras["panel"] == PANEL
    assert {"camelot-py", "playa-pdf", "opencv-python-headless"} <= set(corpus_baseline.DISTRIBUTIONS)


def test_regenerate_refuses_without_camelot(monkeypatch, capsys):
    real = metadata.version

    def version(name):
        if name == "camelot-py":
            raise metadata.PackageNotFoundError(name)
        return real(name)

    monkeypatch.setattr(corpus_baseline.metadata, "version", version)
    assert any("camelot-py" in line for line in corpus_baseline._refusals())
    # regenerate and verify share _refusals(): both stop before any compile.
    assert corpus_baseline.regenerate() == 2
    assert corpus_baseline.verify() == 2
    assert "camelot-py" in capsys.readouterr().err


def test_ci_installs_the_panel_extra():
    ci = (REPO / ".github" / "workflows" / "ci.yml").read_text()
    job = ci.split("\n  test:", 1)[1].split("\n  substrate", 1)[0] if "\n  substrate" in ci else ci
    installs = [ln for ln in job.splitlines() if "pip install -e" in ln]
    assert installs and "panel" in installs[0]


def test_the_baseline_was_regenerated_from_this_tree():
    recorded = json.loads((BASELINE / "inputs.json").read_text())["fingerprint"]
    assert corpus_baseline.fingerprint(REPO) == recorded, (
        "an input of the compile changed since tests/corpus-baseline/ was regenerated; run "
        "`PYTHONPATH=src .venv/bin/python scripts/corpus_baseline.py regenerate` and commit "
        "the result (its git diff is this change's blast radius)")


def test_the_baseline_holds_exactly_the_listed_documents():
    stems = {Path(p).stem for p in corpus_baseline.DOCUMENTS}
    assert len(stems) == len(corpus_baseline.DOCUMENTS) == 11
    assert {p.stem for p in BASELINE.glob("*.json")} - {"inputs"} == stems
    recorded = json.loads((BASELINE / "inputs.json").read_text())["documents"]
    assert sorted(d["path"] for d in recorded) == sorted(corpus_baseline.DOCUMENTS)


def _git(root: Path, *args: str) -> None:
    subprocess.run(["git", *args], cwd=root, check=True, capture_output=True)


def test_the_fingerprint_moves_with_every_input_class_and_only_with_inputs(tmp_path):
    files = {
        "src/iladub/etkl/m.py": "x = 1\n",
        "vocab/queries/q.rq": "SELECT * {}\n",
        "readings/boxhead/r.json": "{}\n",
        "pyproject.toml": "[project]\n",
        "scripts/corpus_baseline.py": "# s\n",
        "scripts/corpus_verdict_snapshot.py": "# s\n",
        "tests/ground-truth/d/t.csv": "a,b\n",
        "tests/t.py": "# not an input\n",
        "docs/d.md": "not an input\n",
    }
    for rel, text in files.items():
        (tmp_path / rel).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / rel).write_text(text)
    _git(tmp_path, "init", "-q")
    _git(tmp_path, "add", "-A")
    base = corpus_baseline.fingerprint(tmp_path)

    for rel, text in files.items():
        (tmp_path / rel).write_text(text + "#\n")
        moved = corpus_baseline.fingerprint(tmp_path) != base
        (tmp_path / rel).write_text(text)
        is_input = rel.startswith("tests/ground-truth/") or not rel.startswith(("tests/", "docs/"))
        assert moved == is_input, f"{rel}: fingerprint moved={moved}, is an input={is_input}"
    assert corpus_baseline.fingerprint(tmp_path) == base


def _region_reasons(baseline_dir: Path) -> list[str]:
    """Every `pages[*].regions[*].reason` of the documents `corpus_baseline.DOCUMENTS` lists,
    read from the snapshots under `baseline_dir`."""
    assert corpus_baseline.DOCUMENTS, "no documents listed: a vacuous scan"
    reasons: list[str] = []
    for p in corpus_baseline.DOCUMENTS:
        snap = json.loads((baseline_dir / f"{Path(p).stem}.json").read_text())
        for page in snap["pages"]:
            reasons.extend(r["reason"] for r in page["regions"])
    return reasons


def test_multi_table_ambiguous_fires_nowhere_in_the_baseline():
    """tab:01 (R74 spec § 4.1, § 11.2 F8): no region of any baseline document escalates
    MULTI_TABLE_AMBIGUOUS, and the scan read at least one region (a vacuous pass fails)."""
    reasons = _region_reasons(BASELINE)
    assert reasons, "no region was read"
    assert "MULTI_TABLE_AMBIGUOUS" not in reasons
