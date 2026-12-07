import csv
import json
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


def run_stage(stage, inp, out=None):
    cmd = [str(ROOT / "run.sh"), stage, "--input", str(inp)]
    if out:
        cmd += ["--output", str(out)]
    return subprocess.run(cmd, capture_output=True, text=True)


def read(path):
    return Path(path).read_text(encoding="utf-8")


def test_wordcount(tmp_path):
    (tmp_path / "titles.txt").write_text("Mouse Gamer\nMouse sem fio\ngamer Mouse\n", encoding="utf-8")
    out = tmp_path / "wordcount.csv"
    assert run_stage("wordcount", tmp_path / "titles.txt", out).returncode == 0
    assert read(out) == "word,count\nMouse,3\nGamer,1\nfio,1\ngamer,1\nsem,1\n"


def test_nosql_roundtrip_and_query(tmp_path):
    from mercadofacil.stages.nosql import parse, print_catalog

    raw = json.dumps([
        {"title": "A", "price": "10.5", "brand": "x", "category": "livros", "product_id": "2"},
        {"product_id": 1, "category": "livros", "brand": "y", "price": 3, "title": "B"},
        {"product_id": 3, "category": "games", "brand": "z", "price": 9.99, "title": "C"},
    ])
    once = parse(raw)
    assert parse(print_catalog(once)) == once
    assert list(once[0].keys()) == ["product_id", "category", "brand", "price", "title"]
    assert isinstance(once[0]["product_id"], int) and isinstance(once[0]["price"], float)
    (tmp_path / "products.json").write_text(raw)
    out = tmp_path / "q.json"
    assert run_stage("nosql", tmp_path / "products.json", out).returncode == 0
    assert json.loads(read(out)) == {"games": 1, "livros": 2}


def test_nlp(tmp_path):
    rows = [
        {"review_id": 2, "rating": 1, "text": "produto pessimo quebrou"},
        {"review_id": 1, "rating": 5, "text": "adorei excelente produto"},
        {"review_id": 3, "rating": 3, "text": "excelente mas ruim"},
        {"review_id": 4, "rating": 3, "text": ""},
    ]
    (tmp_path / "reviews.jsonl").write_text("\n".join(json.dumps(r) for r in rows))
    out = tmp_path / "s.csv"
    assert run_stage("nlp", tmp_path / "reviews.jsonl", out).returncode == 0
    assert read(out) == "review_id,tokens,sentiment\n1,3,pos\n2,3,neg\n3,3,neu\n4,0,neu\n"


def test_dw_viz_chain(tmp_path):
    (tmp_path / "revenue_by_category.csv").write_text(
        "category,revenue\na,10.00\nb,30.00\nc,30.00\nd,5.50\ne,1.00\nf,0.10\n")
    top = tmp_path / "top_categories.csv"
    assert run_stage("dw", tmp_path / "revenue_by_category.csv", top).returncode == 0
    assert read(top) == "category,revenue,rank\nb,30.00,1\nc,30.00,2\na,10.00,3\nd,5.50,4\ne,1.00,5\n"
    dash = tmp_path / "dashboard_dataset.csv"
    assert run_stage("viz", top, dash).returncode == 0
    lines = read(dash).splitlines()
    assert lines[0] == "category,revenue,rank,pct_share"
    assert lines[1] == "b,30.00,1,39.22"  # 30/76.5*100


def test_errors():
    assert run_stage("naoexiste", "/tmp", "/tmp/x").returncode != 0
    assert run_stage("wordcount", "/nao/existe.txt", "/tmp/x.csv").returncode != 0


def test_ml_and_spark_stages(tmp_path):
    pytest.importorskip("pyarrow")
    pytest.importorskip("pyspark")
    # smoke test: requer o ambiente Docker; use data/amostra para a conferência completa.
    sample = ROOT / "data" / "amostra"
    if not sample.exists():
        pytest.skip("data/amostra ausente")
    for stage, f, o in [("ml", "features.parquet", "m.json"), ("rdd", "events.jsonl", "r.csv"),
                        ("stream", "events.jsonl", "s.csv"), ("sql", ".", "c.csv")]:
        inp = sample if f == "." else sample / f
        r = run_stage(stage, inp, tmp_path / o)
        assert r.returncode == 0, r.stderr
