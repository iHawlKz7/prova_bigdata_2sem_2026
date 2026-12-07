"""Estágio viz: dataset do dashboard com pct_share."""
from decimal import Decimal

from mercadofacil.common import read_csv, resolve, write_csv


def compute(path):
    rows = read_csv(path)
    total = sum((Decimal(r["revenue"]) for r in rows), Decimal(0))
    out = []
    for r in sorted(rows, key=lambda r: int(r["rank"])):
        pct = (Decimal(r["revenue"]) / total * 100) if total else Decimal(0)
        out.append((r["category"], f"{Decimal(r['revenue']):.2f}", int(r["rank"]), f"{pct:.2f}"))
    return out


def run(input_path, output_path):
    write_csv(output_path, ["category", "revenue", "rank", "pct_share"], compute(resolve(input_path, "top_categories.csv")))
