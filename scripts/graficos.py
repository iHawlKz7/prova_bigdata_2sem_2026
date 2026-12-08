"""Gera os PNGs de docs/img a partir de dashboard_dataset.csv e sentiment.csv/reviews."""
import csv, os, sys
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

dash = sys.argv[1]; out = sys.argv[2] if len(sys.argv) > 2 else "docs/img"
os.makedirs(out, exist_ok=True)
rows = sorted(csv.DictReader(open(dash, encoding="utf-8")), key=lambda r: int(r["rank"]))
cats = [r["category"] for r in rows]; rev = [float(r["revenue"]) for r in rows]; pct = [float(r["pct_share"]) for r in rows]

fig, ax = plt.subplots(figsize=(8, 4.5))
ax.barh(cats[::-1], rev[::-1], color="#2a6f97")
for i, v in enumerate(rev[::-1]):
    ax.text(v, i, f" R$ {v:,.2f}", va="center", fontsize=8)
ax.set_xlabel("Receita (R$)"); ax.set_title("Receita das 5 maiores categorias"); ax.margins(x=0.18)
fig.tight_layout(); fig.savefig(os.path.join(out, "receita_top_categorias.png"), dpi=150); plt.close(fig)

fig, ax = plt.subplots(figsize=(8, 3.2))
left = 0
colors = ["#1b4965", "#2a6f97", "#61a5c2", "#a9d6e5", "#cfe6ef"]
for c, p, col in zip(cats, pct, colors):
    ax.barh([0], [p], left=left, color=col, label=f"{c} ({p:.1f}%)"); left += p
ax.set_xlim(0, 100); ax.set_yticks([]); ax.set_xlabel("% da receita do Top 5")
ax.set_title("Participação de cada categoria no Top 5"); ax.legend(fontsize=7, ncol=3, loc="upper center", bbox_to_anchor=(0.5, -0.35))
fig.tight_layout(); fig.savefig(os.path.join(out, "participacao_top5.png"), dpi=150); plt.close(fig)
