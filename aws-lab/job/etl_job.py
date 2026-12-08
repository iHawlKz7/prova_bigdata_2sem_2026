"""Job PySpark: raw -> silver (validado, tipado) -> gold (tabelas de negócio).
Roda no Glue 4.0 (args --input/--output com s3://) e localmente (paths em disco).

  local: python aws-lab/job/etl_job.py --input aws-lab/data/pequeno --output /tmp/lake
  glue : --input s3://<bucket>/raw --output s3://<bucket>
"""
import argparse
import os
import sys

from pyspark.sql import SparkSession, Window
from pyspark.sql import functions as F

DOMINIO = ["view", "add_to_cart", "purchase"]


def join_path(base, *parts):
    return "/".join([base.rstrip("/")] + list(parts))


def exists_local(path):
    return path.startswith("s3") or os.path.exists(path)


def read_events(spark, raw):
    """Prefere JSONL (arquivo bruto); cai para Parquet se for o único formato."""
    jl, pq = join_path(raw, "events.jsonl"), join_path(raw, "events.parquet")
    if not exists_local(raw) or (not raw.startswith("s3") and not os.path.exists(jl) and not os.path.exists(pq)):
        raise FileNotFoundError(f"sem events.* em {raw}")
    if raw.startswith("s3") or os.path.exists(jl):
        try:
            return spark.read.json(jl)
        except Exception:
            pass
    return spark.read.parquet(pq)


def read_products(spark, raw):
    pj, pq = join_path(raw, "products.json"), join_path(raw, "products.parquet")
    if raw.startswith("s3") or os.path.exists(pj):
        try:
            return spark.read.option("multiLine", True).json(pj)
        except Exception:
            pass
    return spark.read.parquet(pq)


def silver_events(df):
    """Retorna (validos, rejeitados_com_motivo). Regras documentadas em REGRAS_SILVER.md."""
    t = df.select(
        F.col("event_id").cast("string").alias("event_id"),
        F.col("user_id").cast("long").alias("user_id"),
        F.col("product_id").cast("long").alias("product_id"),
        F.col("event_type").cast("string").alias("event_type"),
        F.col("price").cast("double").alias("price"),
        F.col("ts").cast("long").alias("ts"),
    )
    motivo = (
        F.when(F.col("event_id").isNull() | (F.trim(F.col("event_id")) == ""), "event_id_nulo")
        .when(F.col("user_id").isNull(), "user_id_nulo_ou_invalido")
        .when(F.col("product_id").isNull(), "product_id_nulo_ou_invalido")
        .when(F.col("event_type").isNull(), "event_type_nulo")
        .when(~F.col("event_type").isin(DOMINIO), "event_type_fora_do_dominio")
        .when(F.col("price").isNull(), "price_nulo_ou_invalido")
        .when((F.col("price") <= 0) | F.col("price").isin(float("nan")), "price_invalido")
        .when(F.col("ts").isNull() | (F.col("ts") <= 0), "ts_invalido")
    )
    t = t.withColumn("motivo", motivo)
    ruins, ok = t.where("motivo IS NOT NULL"), t.where("motivo IS NULL").drop("motivo")
    w = Window.partitionBy("event_id").orderBy(F.col("ts").asc(), F.col("user_id").asc())
    ok = ok.withColumn("_rn", F.row_number().over(w))
    dups = ok.where("_rn > 1").drop("_rn").withColumn("motivo", F.lit("event_id_duplicado"))
    ok = ok.where("_rn = 1").drop("_rn").withColumn("dt", F.to_date(F.from_unixtime("ts")))
    return ok, ruins.unionByName(dups)


def silver_products(df):
    t = df.select(
        F.col("product_id").cast("long").alias("product_id"),
        F.col("category").cast("string").alias("category"),
        F.col("brand").cast("string").alias("brand"),
        F.col("price").cast("double").alias("price"),
        F.col("title").cast("string").alias("title"),
    )
    t = t.withColumn(
        "motivo",
        F.when(F.col("product_id").isNull(), "product_id_nulo")
        .when(F.col("category").isNull() | (F.trim(F.col("category")) == ""), "category_nula")
        .when(F.col("price").isNull() | (F.col("price") <= 0), "price_invalido"),
    )
    ruins, ok = t.where("motivo IS NOT NULL"), t.where("motivo IS NULL").drop("motivo")
    w = Window.partitionBy("product_id").orderBy(F.col("title").asc_nulls_last())
    ok = ok.withColumn("_rn", F.row_number().over(w))
    dups = ok.where("_rn > 1").drop("_rn").withColumn("motivo", F.lit("product_id_duplicado"))
    return ok.where("_rn = 1").drop("_rn"), ruins.unionByName(dups)


def gold_tables(ev, pr):
    j = ev.join(F.broadcast(pr.select("product_id", "category")), "product_id", "inner")
    receita = (
        j.where(F.col("event_type") == "purchase")
        .groupBy("category")
        .agg(F.round(F.sum("price"), 2).alias("revenue"), F.count("*").alias("compras"))
        .orderBy("category")
    )
    funil = (
        j.groupBy("category")
        .agg(
            F.sum((F.col("event_type") == "view").cast("int")).alias("views"),
            F.sum((F.col("event_type") == "add_to_cart").cast("int")).alias("add_to_cart"),
            F.sum((F.col("event_type") == "purchase").cast("int")).alias("purchases"),
        )
        .withColumn("taxa_conversao", F.round(F.col("purchases") / F.col("views"), 4))
        .orderBy("category")
    )
    return receita, funil


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", required=True)
    ap.add_argument("--output", required=True)
    args, _ = ap.parse_known_args(argv)  # o Glue injeta argumentos extras (--JOB_NAME etc.)

    spark = SparkSession.builder.appName("mercadofacil-etl").getOrCreate()
    spark.conf.set("spark.sql.session.timeZone", "UTC")
    out = lambda *p: join_path(args.output, *p)  # noqa: E731

    ev_ok, ev_bad = silver_events(read_events(spark, args.input))
    pr_ok, pr_bad = silver_products(read_products(spark, args.input))

    ev_ok.write.mode("overwrite").partitionBy("event_type").parquet(out("silver", "events"))
    pr_ok.write.mode("overwrite").parquet(out("silver", "products"))
    ev_bad.write.mode("overwrite").parquet(out("quarentena", "events"))
    pr_bad.write.mode("overwrite").parquet(out("quarentena", "products"))

    ev_s = spark.read.parquet(out("silver", "events"))
    pr_s = spark.read.parquet(out("silver", "products"))
    receita, funil = gold_tables(ev_s, pr_s)
    receita.write.mode("overwrite").parquet(out("gold", "receita_por_categoria"))
    funil.write.mode("overwrite").parquet(out("gold", "funil_por_categoria"))
    print(f"silver events={ev_s.count()} quarentena events={ev_bad.count()}")
    spark.stop()


if __name__ == "__main__":
    sys.exit(main())
