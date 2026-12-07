import json
import threading
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor

import pytest

from mercadofacil.stages.api import create_server


@pytest.fixture(scope="module")
def base(tmp_path_factory):
    d = tmp_path_factory.mktemp("api")
    (d / "revenue_by_category.csv").write_text("category,revenue\nZeta,1.00\nAçaí & Co,20.50\n", encoding="utf-8")
    (d / "top_categories.csv").write_text("category,revenue,rank\nAçaí & Co,20.50,1\nZeta,1.00,2\n", encoding="utf-8")
    (d / "dashboard_dataset.csv").write_text(
        "category,revenue,rank,pct_share\nAçaí & Co,20.50,1,95.35\nZeta,1.00,2,4.65\n", encoding="utf-8")
    (d / "pipeline_summary.json").write_text(json.dumps({"top_category": "Açaí & Co"}), encoding="utf-8")
    srv = create_server(str(d), "127.0.0.1", 0)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{srv.server_address[1]}"
    srv.shutdown()


def call(url, method="GET"):
    req = urllib.request.Request(url, method=method)
    try:
        with urllib.request.urlopen(req) as r:
            return r.status, json.loads(r.read().decode("utf-8")), r.headers
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read().decode("utf-8")), e.headers


def test_health(base):
    s, b, h = call(base + "/health")
    assert (s, b) == (200, {"status": "ok"}) and "utf-8" in h["Content-Type"]


def test_receita_lista_e_item(base):
    s, b, _ = call(base + "/receita-por-categoria")
    assert [d["category"] for d in b] == sorted(d["category"] for d in b)
    s, b, _ = call(base + "/receita-por-categoria/A%C3%A7a%C3%AD%20%26%20Co")
    assert (s, b["revenue"]) == (200, "20.50")
    s, b, _ = call(base + "/receita-por-categoria/nada")
    assert s == 404 and "erro" in b


def test_top_e_resumo(base):
    s, b, _ = call(base + "/top-categorias")
    assert b[0] == {"category": "Açaí & Co", "pct_share": "95.35", "rank": 1, "revenue": "20.50"}
    assert call(base + "/resumo")[1] == {"top_category": "Açaí & Co"}


def test_404_405(base):
    assert call(base + "/xyz")[0] == 404
    assert call(base + "/xyz", "POST")[0] == 404
    s, b, _ = call(base + "/health", "POST")
    assert s == 405 and "erro" in b


def test_concorrencia(base):
    with ThreadPoolExecutor(32) as ex:
        res = list(ex.map(lambda _: call(base + "/top-categorias")[0], range(200)))
    assert set(res) == {200}
