"""Estágio nlp: tokens e sentimento por léxico."""
from mercadofacil.common import iter_jsonl, resolve, write_csv

POS = set("excelente adorei recomendo otima rapida satisfeito perfeito funcionou bem gostei muito bastante super qualidade".split())
NEG = set("pessimo quebrou nao ruim defeito horrivel decepcionado fraco perda".split())


def classify(text):
    tokens = text.split()
    p = sum(1 for t in tokens if t.lower() in POS)
    n = sum(1 for t in tokens if t.lower() in NEG)
    return len(tokens), ("pos" if p > n else "neg" if n > p else "neu")


def compute(path):
    rows = []
    for r in iter_jsonl(path):
        tokens, s = classify(r.get("text") or "")
        rows.append((int(r["review_id"]) if str(r["review_id"]).isdigit() else r["review_id"], tokens, s))
    rows.sort(key=lambda x: x[0])
    return rows


def run(input_path, output_path):
    rows = compute(resolve(input_path, "reviews.jsonl"))
    write_csv(output_path, ["review_id", "tokens", "sentiment"], rows)
