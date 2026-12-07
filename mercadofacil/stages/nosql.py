"""Estágio nosql: catálogo como coleção de documentos (modelo orientado a
documentos) + consulta por pipeline de agregação ($group), estilo MongoDB."""
import json

from mercadofacil.common import resolve, write_json

FIELDS = ["product_id", "category", "brand", "price", "title"]


def _normalize(doc):
    d = {k: doc.get(k) for k in FIELDS}
    d["product_id"] = int(d["product_id"])
    d["price"] = float(d["price"])
    return d


def parse(text):
    """texto JSON (array) -> lista de documentos normalizados."""
    return [_normalize(d) for d in json.loads(text)]


def print_catalog(docs):
    """lista de documentos -> texto JSON (array)."""
    return json.dumps([_normalize(d) for d in docs], ensure_ascii=False, indent=2)


class DocumentCollection:
    def __init__(self, docs):
        self.docs = list(docs)

    def aggregate(self, pipeline):
        data = self.docs
        for stage in pipeline:
            if "$match" in stage:
                cond = stage["$match"]
                data = [d for d in data if all(d.get(k) == v for k, v in cond.items())]
            elif "$group" in stage:
                spec = stage["$group"]
                key = spec["_id"].lstrip("$")
                out = {}
                for d in data:
                    g = d.get(key)
                    acc = out.setdefault(g, {"_id": g, "n": 0})
                    acc["n"] += 1
                data = list(out.values())
            else:
                raise ValueError(f"operador não suportado: {stage}")
        return data


def run(input_path, output_path):
    src = resolve(input_path, "products.json")
    with open(src, encoding="utf-8") as f:
        coll = DocumentCollection(parse(f.read()))
    result = coll.aggregate([{"$group": {"_id": "$category", "n": {"$sum": 1}}}])
    write_json(output_path, {r["_id"]: r["n"] for r in result if r["_id"] is not None})
