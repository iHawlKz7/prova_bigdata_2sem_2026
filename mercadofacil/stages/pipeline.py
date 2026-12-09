"""Estágio pipeline: encadeia os estágios sobre o diretório bruto."""
import json
import os
import shutil
import tempfile

from mercadofacil.common import read_csv, write_json
from mercadofacil.stages import dw, ml, nlp, nosql, rdd, sql, stream, viz, wordcount


def run(input_path, output_path):
    if not os.path.isdir(input_path):
        raise NotADirectoryError("pipeline espera o diretório bruto da amostra")
    tmp = tempfile.mkdtemp(prefix="pipeline_")
    p = lambda n: os.path.join(tmp, n)  # noqa: E731
    try:
        wordcount.run(input_path, p("wordcount.csv"))
        stream.run(input_path, p("event_counts.csv"))
        nosql.run(input_path, p("catalog_query.json"))
        rdd.run(input_path, p("revenue_by_user.csv"))
        sql.run(input_path, p("revenue_by_category.csv"))
        dw.run(p("revenue_by_category.csv"), p("top_categories.csv"))
        viz.run(p("top_categories.csv"), p("dashboard_dataset.csv"))
        ml.run(input_path, p("ml_metrics.json"))
        nlp.run(input_path, p("sentiment.csv"))

        ranked = [r["category"] for r in sorted(read_csv(p("top_categories.csv")), key=lambda r: int(r["rank"]))]
        sent = {"neg": 0, "neu": 0, "pos": 0}
        for r in read_csv(p("sentiment.csv")):
            sent[r["sentiment"]] += 1
        with open(p("catalog_query.json"), encoding="utf-8") as f:
            prods = json.load(f)
        with open(p("ml_metrics.json"), encoding="utf-8") as f:
            acc = json.load(f)["accuracy"]
        summary = {
            "event_counts": {r["event_type"]: int(r["count"]) for r in read_csv(p("event_counts.csv"))},
            "products_por_categoria": prods,
            "usuarios_com_receita": len(read_csv(p("revenue_by_user.csv"))),
            "categorias_ranqueadas": ranked,
            "top_category": ranked[0] if ranked else None,
            "ml_accuracy": acc,
            "sentiment_counts": sent,
        }
        write_json(output_path, summary)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)