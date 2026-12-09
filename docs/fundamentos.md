# Fundamentos de Big Data – MercadoFacil

> Números extraídos com `python scripts/metricas.py data/amostra` (amostra) e sobre `aws-lab/data/escala` (escala). Substitua os `<…>` pelos valores impressos.

## 1. Características de Big Data (com números)

| V | Evidência | Métrica | Amostra | Escala |
|---|---|---|---|---|
| **Volume** | `events.jsonl` cresce linearmente com o tráfego | bytes, nº de eventos | 7.730 bytes / 60 eventos (0,01 MiB) | 653.947.457 bytes / 5.000.000 eventos (623,65 MiB) |
| **Velocidade** | eventos de clique chegam continuamente; precisam de processamento incremental (`stream`) | eventos/s na janela do dataset | 0,0169 eventos/s | 0,0167 eventos/s |
| **Variedade** | JSONL (eventos), array JSON (catálogo), texto livre (reviews/títulos), Parquet (features) | nº de formatos e de esquemas | 4 formatos | 4 formatos |
| **Veracidade** | duplicatas por `event_id`, tipos fora do domínio, preços inválidos | % de linhas rejeitadas na silver | 0% | 0% |

As métricas foram obtidas por meio de testes executados localmente, sem utilização da AWS. A velocidade representa a frequência de eventos na janela temporal do dataset, e não a velocidade de processamento do Spark.

Justificativa da escolha: Volume e Velocidade justificam o planejamento de uma arquitetura distribuída diante da projeção de crescimento dos dados; Variedade justifica Spark/Parquet e NoSQL; Veracidade justifica silver + quarentena. Valor foi omitido por não ter métrica objetiva nos dados. *Honestidade*: a amostra sozinha não é Big Data; o argumento vale pela projeção (1 TB por base) e pela escala de 5 M de eventos.

## 2. Escalabilidade
**Escolha: escala horizontal** (mais workers Spark/Glue sobre dados particionados em S3), não vertical.
- Por quê: o job é paralelizável por partição (filtro + agregação + join com catálogo pequeno via broadcast); custo é proporcional ao uso (serverless) e sem teto de uma única máquina.
- Trade-offs: sobrecarga de shuffle e de inicialização (minutos de partida do Glue), complexidade operacional, custo de pequenos arquivos; para a amostra, uma máquina é mais rápida. Escala vertical seria mais simples até dezenas de GB, mas esbarra no limite de memória/disco.

## 3. Riscos éticos e de privacidade
- Dados que exigem cuidado: `user_id` (identificador pseudônimo, ainda assim **dado pessoal** quando associável), histórico de navegação/compra (comportamento), texto de `reviews` (pode conter nome, telefone, endereço), futuros dados de pagamento.
- Norma: **LGPD (Lei 13.709/2018)** – finalidade e necessidade (art. 6º), base legal (art. 7º), direitos do titular (art. 18), segurança (art. 46), eliminação ao fim do tratamento.
- Medidas: minimização (só campos usados), pseudonimização/hash de `user_id` com sal fora do repositório, mascarar PII em reviews antes de análises, bucket privado + criptografia + IAM mínimo, retenção definida, trilha de acesso, avaliação de viés no modelo de conversão e não usar perfilamento discriminatório.

## HDFS (conta)

Parâmetros: bloco = 128 MiB, replicação (RF) = 3. Seja S o tamanho de `events.jsonl` em escala (`ls -l aws-lab/data/escala/events.jsonl`).

- **Tamanho do arquivo (S):** 653.947.457 bytes (623,65 MiB).
- **Blocos lógicos:** ⌈653.947.457 / 134.217.728⌉ = 5 blocos.
- **Réplicas físicas:** 5 × 3 = 15 réplicas.
- **Espaço bruto:** 653.947.457 × 3 = 1.961.842.371 bytes (aproximadamente 1.870,96 MiB ou 1,83 GiB). O último bloco ocupa somente o espaço necessário, e não 128 MiB completos.
- **Tamanho do bloco:** blocos grandes reduzem os metadados no NameNode e favorecem a leitura sequencial e o paralelismo (1 split ≈ 1 mapper).
- **Replicação:** tolera falhas de nós e discos (RF 3 permite perder até duas réplicas de cada bloco) e favorece a localidade dos dados, ao custo de três vezes o armazenamento.

Os cálculos foram realizados com base no tamanho real do arquivo de 5 milhões de eventos, gerado localmente com a seed 42. Os valores representam uma estimativa teórica de armazenamento no HDFS, sem execução em um cluster real.
