"""Gera docs/img/arquitetura.png (fonte do desenho)."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

fig, ax = plt.subplots(figsize=(13, 7)); ax.set_xlim(0, 13); ax.set_ylim(0, 7); ax.axis("off")

def box(x, y, w, h, t, c="#dbe9f4", ec="#1b4965"):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.05", fc=c, ec=ec, lw=1.2))
    ax.text(x + w / 2, y + h / 2, t, ha="center", va="center", fontsize=8)

def arr(x1, y1, x2, y2):
    ax.annotate("", (x2, y2), (x1, y1), arrowprops=dict(arrowstyle="->", lw=1.2, color="#333"))

ax.add_patch(FancyBboxPatch((0.2, 3.7), 12.6, 3.0, boxstyle="round,pad=0.05", fc="#fdf6e3", ec="#b58900", lw=1.5, ls="--"))
ax.text(0.4, 6.45, "NUVEM (AWS Learner Lab, us-east-1)", fontsize=9, color="#b58900", weight="bold")
ax.add_patch(FancyBboxPatch((0.2, 0.2), 12.6, 3.2, boxstyle="round,pad=0.05", fc="#eef7ee", ec="#2d6a4f", lw=1.5, ls="--"))
ax.text(0.4, 3.15, "LOCAL (container Docker: Python 3.10 + JDK 17)", fontsize=9, color="#2d6a4f", weight="bold")

box(0.5, 4.8, 1.8, 1.0, "Origem\ngerar_dados.py\n(JSONL/JSON/Parquet)", "#fff")
box(2.8, 4.8, 1.8, 1.0, "S3 raw/\n(sem alteração)")
box(5.1, 4.8, 2.0, 1.0, "Glue Job (PySpark)\nvalida + tipa")
box(7.6, 5.4, 1.8, 0.8, "S3 silver/\nParquet tipado")
box(7.6, 4.3, 1.8, 0.8, "S3 quarentena/\n+ motivo", "#f8d7da", "#842029")
box(9.9, 4.8, 1.5, 1.0, "S3 gold/\nreceita, funil")
box(11.6, 5.3, 1.1, 0.7, "Crawler\n+ Catálogo", "#e8e0f7")
box(11.6, 4.0, 1.1, 0.8, "Athena\n(SQL)", "#e8e0f7")
arr(2.3, 5.3, 2.8, 5.3); arr(4.6, 5.3, 5.1, 5.3); arr(7.1, 5.5, 7.6, 5.7); arr(7.1, 5.1, 7.6, 4.7)
arr(9.4, 5.7, 9.9, 5.4); arr(11.4, 5.3, 11.6, 5.6); arr(12.15, 5.3, 12.15, 4.8)

box(0.5, 1.9, 1.7, 0.9, "data/amostra\n(CSV/JSON/Parquet)", "#fff")
box(2.6, 1.9, 2.3, 0.9, "run.sh\nwordcount · stream · nosql\nrdd · sql · ml · nlp")
box(5.3, 1.9, 1.6, 0.9, "dw → viz\n(CSV)")
box(7.3, 1.9, 1.9, 0.9, "pipeline\npipeline_summary.json")
box(9.6, 1.9, 1.8, 0.9, "API HTTP (api)\n/health /receita-... /resumo", "#ffe8cc", "#c05621")
box(11.7, 1.9, 1.0, 0.9, "Cliente\n(BI/curl)", "#fff")
box(2.6, 0.5, 2.3, 0.8, "Mesmo código Spark do job\nrodando local (volume pequeno)", "#fff")
for a, b in [(2.2, 2.6), (4.9, 5.3), (6.9, 7.3), (9.2, 9.6), (11.4, 11.7)]:
    arr(a, 2.35, b, 2.35)
ax.set_title("MercadoFacil – arquitetura da plataforma de dados", fontsize=11)
fig.savefig("docs/img/arquitetura.png", dpi=150, bbox_inches="tight")
