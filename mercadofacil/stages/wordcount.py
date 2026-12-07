"""Estágio wordcount: MapReduce com as fases explícitas
(split -> map -> combine -> shuffle/partition -> sort -> reduce)."""
import zlib
from collections import defaultdict

from mercadofacil.common import resolve, write_csv

N_REDUCERS = 4
SPLIT_LINES = 1000


def input_splits(lines, size=SPLIT_LINES):
    """Equivalente aos input splits (blocos) do HDFS."""
    buf = []
    for line in lines:
        buf.append(line)
        if len(buf) == size:
            yield buf
            buf = []
    if buf:
        yield buf


def map_phase(split):
    for line in split:
        for word in line.split():
            yield word, 1


def combine_phase(pairs):
    """Combiner: soma local no mapper, reduz tráfego do shuffle."""
    acc = defaultdict(int)
    for k, v in pairs:
        acc[k] += v
    return acc.items()


def partitioner(key, n=N_REDUCERS):
    return zlib.crc32(key.encode("utf-8")) % n


def shuffle_phase(mapped_outputs, n=N_REDUCERS):
    partitions = [defaultdict(list) for _ in range(n)]
    for out in mapped_outputs:
        for k, v in out:
            partitions[partitioner(k, n)][k].append(v)
    return [sorted(p.items()) for p in partitions]  # sort por chave em cada reducer


def reduce_phase(partition):
    return [(k, sum(vs)) for k, vs in partition]


def run(input_path, output_path):
    src = resolve(input_path, "titles.txt")
    with open(src, encoding="utf-8") as f:
        mapped = (combine_phase(map_phase(s)) for s in input_splits(f))
        reduced = []
        for part in shuffle_phase(mapped):
            reduced.extend(reduce_phase(part))
    reduced.sort(key=lambda kv: (-kv[1], kv[0]))
    write_csv(output_path, ["word", "count"], reduced)
