"""Structure of the documented-leak cases (H3): one case per kept catalog source, each with its
files, a loadable spec, parseable queries, labels and complete leaky/clean pairs. The checker is
not run here; the registered self-check (bench/kaggle/check_cases.py) runs the data and queries."""

import csv
import re
from pathlib import Path

import pytest
import sqlglot
import yaml
from sqlglot import exp

from bench.kaggle import check_cases

ROOT = Path(__file__).resolve().parents[2]
CASES = ROOT / "bench/docleaks/cases"
CATALOG = ROOT / "bench/docleaks/catalog.csv"
CASE_KEYS = {
    "catalog_id",
    "title",
    "source_urls",
    "source_kind",
    "license_or_terms",
    "catalog_quote",
    "leak_type",
    "description",
    "fidelity",
    "check",
    "queries",
}
SPEC_KEYS = {"label_table", "entity_keys", "prediction_ts", "label_columns", "time_columns"}
KIND = {
    "postmortem": "postmortem",
    "feature_store_docs": "feature-store-docs",
    "warehouse_blog": "blog",
    "leakage_article": "article",
}
LEAK_TYPES = {f"L{n}" for n in range(1, 8)}


def kept_rows():
    with CATALOG.open(newline="", encoding="utf-8") as handle:
        return {r["id"]: r for r in csv.DictReader(handle) if r["status"] == "kept"}


KEPT = kept_rows()
CASE_IDS = sorted(p.name for p in CASES.iterdir() if (p / "case.yaml").is_file())


def load(case_id, name):
    return yaml.safe_load((CASES / case_id / name).read_text(encoding="utf-8"))


def test_every_kept_source_has_one_case_and_no_case_lacks_a_source():
    assert sorted(KEPT) == CASE_IDS


@pytest.mark.parametrize("case_id", CASE_IDS)
def test_case_cites_its_catalog_row(case_id):
    meta, row = load(case_id, "case.yaml"), KEPT[case_id]
    assert set(meta) >= CASE_KEYS, CASE_KEYS - set(meta)
    assert meta["catalog_id"] == case_id
    assert meta["source_urls"] == [row["url"]]
    assert meta["source_kind"] == [KIND[row["source_kind"]]]
    assert meta["license_or_terms"] == row["license_or_terms"]
    assert " ".join(meta["catalog_quote"].split()) == " ".join(row["quote"].split())
    assert meta["leak_type"] == row["leak_type"]
    assert meta["fidelity"]["level"] in {"faithful", "adapted", "thin"}
    assert meta["fidelity"]["note"].strip()


@pytest.mark.parametrize("case_id", CASE_IDS)
def test_case_files_are_present_and_specs_load(case_id):
    folder = CASES / case_id
    for name in ("case.yaml", "spec.yaml", "schema.yaml", "generate.py", "notes.md"):
        assert (folder / name).is_file(), name
    spec, schema = load(case_id, "spec.yaml"), load(case_id, "schema.yaml")
    assert set(spec) >= SPEC_KEYS, SPEC_KEYS - set(spec)
    assert {"tables", "spine"} <= set(schema)
    listed = {q["file"] for q in load(case_id, "case.yaml")["queries"]}
    assert listed == {p.name for p in folder.glob("*.sql")}
    notes = (folder / "notes.md").read_text(encoding="utf-8")
    for name in listed:
        assert name in notes, name


@pytest.mark.parametrize("case_id", CASE_IDS)
def test_queries_parse_and_pairs_are_complete(case_id):
    meta, spec = load(case_id, "case.yaml"), load(case_id, "spec.yaml")
    required = set(meta["check"]["spine_key"]) | set(spec["entity_keys"])
    required |= {spec["prediction_ts"], *spec["label_columns"]}
    pairs = {}
    for q in meta["queries"]:
        assert q["label"] in {"leaky", "clean"}, q
        assert re.fullmatch(rf"{q['label']}_{q['pair']}\.sql", q["file"]), q
        if q["label"] == "leaky":
            assert q["leak_type"] in LEAK_TYPES, q
        else:
            assert "leak_type" not in q, q
        sql = (CASES / case_id / q["file"]).read_text(encoding="utf-8")
        assert not check_cases.FORBIDDEN_SQL_WORDS.search(sql), q["file"]
        statements = [s for s in sqlglot.parse(sql, read="duckdb") if s is not None]
        assert len(statements) == 1, q["file"]
        assert isinstance(statements[0], exp.Select), q["file"]
        outputs = set(statements[0].named_selects)
        assert required <= outputs, (q["file"], required - outputs)
        pairs.setdefault(q["pair"], []).append(q["label"])
    assert len(pairs) >= 3
    assert all(sorted(labels) == ["clean", "leaky"] for labels in pairs.values()), pairs


@pytest.mark.parametrize("case_id", CASE_IDS)
def test_registered_self_check_passes(case_id):
    notes = check_cases.run_case(check_cases.Case(CASES / case_id), 60)
    assert any(n.startswith("replayed") for n in notes)
