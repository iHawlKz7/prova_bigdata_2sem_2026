"""Estágio rdd: API RDD (baixo nível) -> receita por usuário."""
import json

from mercadofacil.common import fmt2, get_spark, resolve, write_csv


def run(input_path, output_path):
    src = resolve(input_path, "events.jsonl")
    sc = get_spark("rdd").sparkContext
    revenue = (
        sc.textFile(src)
        .filter(lambda l: l.strip() != "")
        .map(json.loads)
        .filter(lambda e: e.get("event_type") == "purchase")
        .map(lambda e: (int(e["user_id"]), float(e["price"])))
        .reduceByKey(lambda a, b: a + b)
        .sortByKey(ascending=True)
    )
    rows = [(str(u), fmt2(r)) for u, r in revenue.collect()]
    write_csv(output_path, ["user_id", "revenue"], rows)
