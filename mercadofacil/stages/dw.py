"""Estágio dw: top 5 categorias por receita, com rank."""
from decimal import Decimal

from mercadofacil.common import read_csv, resolve, write_csv


def compute(path, k=5):
    rows = [(r["category"], Decimal(r["revenue"])) for r in read_csv(path)]
    rows.sort(key=lambda x: (-x[1], x[0]))
    return [(c, f"{rev:.2f}", i) for i, (c, rev) in enumerate(rows[:k], start=1)]


def run(input_path, output_path):
    write_csv(output_path, ["category", "revenue", "rank"], compute(resolve(input_path, "revenue_by_category.csv")))
