"""Estágio sql: Spark SQL sobre DataFrames (parquet) -> receita por categoria."""
import os

from mercadofacil.common import fmt2, get_spark, resolve, write_csv

QUERY = """
SELECT p.category AS category, SUM(e.price) AS revenue
FROM events e
JOIN products p ON e.product_id = p.product_id
WHERE e.event_type = 'purchase'
GROUP BY p.category
"""


def compute(spark, indir):
    ev = spark.read.parquet(resolve(indir, "events.parquet"))
    pr = spark.read.parquet(resolve(indir, "products.parquet"))
    ev.createOrReplaceTempView("events")
    pr.createOrReplaceTempView("products")
    rows = spark.sql(QUERY).collect()
    return sorted(((r["category"], float(r["revenue"])) for r in rows if r["category"] is not None))


def run(input_path, output_path):
    if not os.path.isdir(input_path):
        raise NotADirectoryError("sql espera um diretório com events.parquet e products.parquet")
    rows = compute(get_spark("sql"), input_path)
    write_csv(output_path, ["category", "revenue"], [(c, fmt2(r)) for c, r in rows])
