"""Estágio stream: Spark Structured Streaming consumindo o arquivo como fluxo
de micro-lotes (um arquivo de entrada por gatilho) e acumulando a contagem."""
import os
import shutil
import tempfile

from mercadofacil.common import get_spark, resolve, write_csv

CHUNK_LINES = 1000


def _split_into_stream_dir(src, outdir):
    n, idx, buf = 0, 0, []

    def flush():
        nonlocal idx, buf
        if buf:
            with open(os.path.join(outdir, f"chunk-{idx:06d}.jsonl"), "w", encoding="utf-8") as o:
                o.writelines(buf)
            idx += 1
            buf = []

    with open(src, encoding="utf-8") as f:
        for line in f:
            if line.strip():
                buf.append(line if line.endswith("\n") else line + "\n")
                n += 1
                if len(buf) == CHUNK_LINES:
                    flush()
    flush()
    return n


def run(input_path, output_path):
    from pyspark.sql.types import StringType, StructField, StructType

    src = resolve(input_path, "events.jsonl")
    tmp = tempfile.mkdtemp(prefix="stream_")
    try:
        indir = os.path.join(tmp, "in")
        os.makedirs(indir)
        _split_into_stream_dir(src, indir)
        spark = get_spark("stream")
        schema = StructType([StructField("event_type", StringType())])
        events = (
            spark.readStream.schema(schema)
            .option("maxFilesPerTrigger", 1)  # um micro-lote por arquivo
            .json(indir)
        )
        counts = events.where("event_type IS NOT NULL").groupBy("event_type").count()
        q = (
            counts.writeStream.outputMode("complete")
            .format("memory")
            .queryName("event_counts")
            .trigger(availableNow=True)
            .start()
        )
        q.awaitTermination()
        rows = spark.sql("SELECT event_type, count FROM event_counts").collect()
        out = sorted((r["event_type"], int(r["count"])) for r in rows)
        write_csv(output_path, ["event_type", "count"], out)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
