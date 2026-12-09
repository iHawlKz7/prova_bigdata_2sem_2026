"""Cruza o sentimento calculado (saída de `./run.sh nlp`) com o rating original.

Uso (na raiz do projeto):
  ./run.sh nlp --input data/amostra/reviews.jsonl --output /tmp/sentiment.csv
  python3 scripts/sentimento_vs_rating.py data/amostra/reviews.jsonl /tmp/sentiment.csv

Só usa a biblioteca padrão. Imprime tabelas em Markdown para colar em docs/analise.md.
"""
import csv
import json
import os
import sys
from collections import Counter, defaultdict

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from mercadofacil.stages.nlp import classify  # classificador usado pelo estágio nlp

reviews_path, csv_path = sys.argv[1], sys.argv[2]

reviews = {}
with open(reviews_path, encoding="utf-8") as f:
    for line in f:
        if line.strip():
            r = json.loads(line)
            reviews[str(r["review_id"])] = r
with open(csv_path, encoding="utf-8", newline="") as f:
    sent = {str(r["review_id"]): r["sentiment"] for r in csv.DictReader(f)}

# Conferências de consistência entre os três arquivos
faltando = set(reviews) ^ set(sent)
if faltando:
    sys.exit(f"ERRO: review_id presentes em só um dos arquivos: {sorted(faltando)[:5]}...")
divergentes = [i for i, r in reviews.items() if classify(r.get("text") or "")[1] != sent[i]]
if divergentes:
    sys.exit(f"ERRO: o CSV difere do classificador em {len(divergentes)} reviews: {divergentes[:5]}")

classes = ["neg", "neu", "pos"]
cruz = defaultdict(Counter)
notas = defaultdict(list)
for i, r in reviews.items():
    cruz[int(r["rating"])][sent[i]] += 1
    notas[sent[i]].append(int(r["rating"]))

print(f"Total de reviews: {len(reviews)}  |  contagem por sentimento: "
      f"{ {c: len(notas[c]) for c in classes} }\n")
print("Tabela cruzada (linhas = rating, colunas = sentimento calculado)\n")
print("| rating | neg | neu | pos | total |\n|---:|---:|---:|---:|---:|")
for rt in sorted(cruz):
    n = [cruz[rt][c] for c in classes]
    print(f"| {rt} | {n[0]} | {n[1]} | {n[2]} | {sum(n)} |")

print("\nRating médio por sentimento calculado\n")
print("| sentimento | reviews | rating médio |\n|---|---:|---:|")
for c in classes:
    m = f"{sum(notas[c]) / len(notas[c]):.2f}" if notas[c] else "–"
    print(f"| {c} | {len(notas[c])} | {m} |")

# Convenção usada SÓ para medir concordância: 1-2 = neg, 3 = neu, 4-5 = pos
esperado = lambda rt: "neg" if rt <= 2 else ("neu" if rt == 3 else "pos")  # noqa: E731
acertos = sum(1 for i, r in reviews.items() if esperado(int(r["rating"])) == sent[i])
print(f"\nConcordância com a convenção (1-2=neg, 3=neu, 4-5=pos): "
      f"{acertos}/{len(reviews)} = {acertos / len(reviews):.1%}")
