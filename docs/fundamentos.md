# Fundamentos de Big Data – MercadoFacil

> Números extraídos com `python scripts/metricas.py data/amostra` (amostra) e sobre `aws-lab/data/escala` (escala). Substitua os `<…>` pelos valores impressos.

## 1. Características de Big Data (com números)
| V | Evidência | Métrica | Amostra | Escala |
|---|---|---|---|---|
| **Volume** | `events.jsonl` cresce linearmente com o tráfego | bytes, nº de eventos | <n> / <MiB> | 5.000.000 / <MiB> |
| **Velocidade** | eventos de clique chegam continuamente; precisam de processamento incremental (`stream`) | eventos/s na janela do dataset | <x> | <x> |
| **Variedade** | JSONL (eventos), array JSON (catálogo), texto livre (reviews/títulos), Parquet (features) | nº de formatos e de esquemas | 4 formatos | 4 formatos |
| **Veracidade** | duplicatas por `event_id`, tipos fora do domínio, preços inválidos | % de linhas rejeitadas na silver | <x%> | <x%> |

Justificativa da escolha: Volume e Velocidade sustentam a necessidade de processamento distribuído; Variedade justifica Spark/Parquet e NoSQL; Veracidade justifica silver + quarentena. Valor foi omitido por não ter métrica objetiva nos dados. *Honestidade*: a amostra sozinha não é Big Data; o argumento vale pela projeção (1 TB por base) e pela escala de 5 M de eventos.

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

- Blocos lógicos = ⌈S / 128 MiB⌉; réplicas físicas = blocos × 3.
- Espaço bruto = S × 3 (o último bloco ocupa só o que tem, não 128 MiB).
- Exemplo com a medição <S bytes>: blocos = <⌈S/134217728⌉>; réplicas = <3×blocos>; espaço bruto = <3×S>.
  *(Referência: 5 M eventos × ≈150 B ≈ 715 MiB → 6 blocos, 18 réplicas, ≈ 2,1 GiB.)*
- **Tamanho do bloco**: grande reduz metadados no NameNode e favorece leitura sequencial; é a unidade de paralelismo (1 split ≈ 1 mapper). **Replicação**: tolera falha de nós/discos (RF 3 suporta perder 2 réplicas) e dá localidade de dados, ao custo de 3× o armazenamento.
