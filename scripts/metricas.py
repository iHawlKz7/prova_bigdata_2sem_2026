"""Calcula os números reais para docs/fundamentos.md e analise.md.
Uso: python scripts/metricas.py <dir_com_events.jsonl_e_products.json> [reviews.jsonl]"""
import json, math, os, sys
from collections import Counter

d = sys.argv[1]
ev = os.path.join(d, "events.jsonl")
n, types, users, prods, tmin, tmax, nulls = 0, Counter(), set(), set(), None, None, 0
for line in open(ev, encoding="utf-8"):
    e = json.loads(line); n += 1
    types[e["event_type"]] += 1; users.add(e["user_id"]); prods.add(e["product_id"])
    t = e["ts"]; tmin = t if tmin is None else min(tmin, t); tmax = t if tmax is None else max(tmax, t)
    nulls += any(e.get(k) is None for k in ("event_id", "user_id", "product_id", "event_type", "price", "ts"))
size = os.path.getsize(ev); span = max(tmax - tmin, 1)
print(f"eventos={n} bytes={size} ({size/2**20:.2f} MiB) bytes/evento={size/n:.1f}")
print(f"usuarios_distintos={len(users)} produtos_distintos={len(prods)} tipos={dict(types)}")
print(f"janela_s={span} ({span/86400:.1f} dias) taxa_media={n/span:.4f} eventos/s")
print(f"linhas_com_nulos={nulls} ({nulls/n:.4%})")
B = 128 * 2**20; blocks = math.ceil(size / B)
print(f"HDFS: blocos(128MiB)={blocks} replicas={blocks*3} espaco_bruto={size*3/2**20:.2f} MiB (RF=3)")
