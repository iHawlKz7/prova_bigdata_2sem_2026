# Registro de decisões técnicas

## Ambiente (Dockerfile)
- **Escolha:** `python:3.10-slim-bookworm` + `openjdk-17-jre-headless` + `procps` + `tini`; `pip install -r requirements.txt`.
- **Alternativa:** imagem `apache/spark` (já traz JVM/Spark) ou `ubuntu` + `deadsnakes`.
- **Por quê:** o enunciado exige Python 3.10 e JDK 17 exatos; a imagem oficial slim dá controle fino e é pequena. JRE basta (PySpark não compila Java). `procps` é exigido pelos scripts do Spark; `tini` encerra processos filhos (API e JVM) corretamente.
- **Limitações:** build depende de rede (apt/pip); se `requirements.txt` não fixar versões, o build pode variar.

## wordcount
- **Escolha:** MapReduce em Python puro com split → map → combiner → partição (crc32) → sort → reduce.
- **Alternativa:** Hadoop Streaming / PySpark `reduceByKey`.
- **Por quê:** `titles.txt` é pequeno; a competência pedida é o paradigma com etapas explícitas, e o combiner mostra a redução de tráfego do shuffle sem subir um cluster.
- **Limitações:** reducers executam em sequência num único processo (sem paralelismo real); memória proporcional ao nº de palavras distintas.

## stream
- **Escolha:** Spark Structured Streaming, fonte de arquivos, 1 arquivo/micro-lote, `groupBy().count()` em modo `complete`, `trigger(availableNow)`.
- **Alternativa:** Kafka + consumidor Python.
- **Por quê:** não há broker na prova nem rede; o file source entrega semântica de fluxo (micro-lotes, estado acumulado) com a mesma engine dos demais estágios.
- **Limitações:** o arquivo é fatiado em chunks de 1000 linhas num diretório temporário; não há ordenação por tempo de evento nem watermark; sem Kafka não se exercita particionamento/offsets.

## nosql
- **Escolha:** modelo de **documentos** (cada produto = documento JSON) e agregação estilo `$group`.
- **Alternativas:** chave-valor (sem consulta por categoria), colunar (Cassandra), grafo.
- **Por quê:** catálogo tem atributos que variam por categoria e é lido por produto inteiro; documento mantém tudo junto e agrega por qualquer campo.
- **Limitações:** coleção em memória (sem índices nem distribuição); round-trip testado em `tests/test_stages.py`.

## rdd
- **Escolha:** `sc.textFile → filter → map → reduceByKey → sortByKey`.
- **Alternativa:** `groupByKey` (move todos os valores, pior) ou DataFrame (proibido no estágio).
- **Por quê:** `reduceByKey` combina por partição antes do shuffle; ordenar numericamente exige `user_id` como `int`.
- **Limitações:** soma de `float` pode diferir em ~1e-9 conforme a ordem de redução (mitigado pelo arredondamento em 2 casas).

## sql
- **Escolha:** DataFrames de Parquet + `createOrReplaceTempView` + SQL (JOIN e GROUP BY); ordenação final em Python.
- **Alternativa:** API de DataFrame (`join/groupBy`) ou pandas.
- **Por quê:** o enunciado exige agregação em SQL; Parquet é colunar e só lê `price`, `event_type`, `product_id`.
- **Limitações:** produtos com `product_id` duplicado multiplicariam receita (a silver na nuvem deduplica; aqui assume-se catálogo único).

## ml
- **Escolha:** scikit-learn conforme configuração exigida; sem `event_type_idx`.
- **Alternativa:** Spark MLlib.
- **Por quê:** `features.parquet` cabe em memória e sklearn reproduz exatamente `random_state=42`.
- **Limitações:** não escala para dados que não cabem na RAM; acurácia sozinha engana em classes desbalanceadas (ver `analise.md`).

## nlp
- **Escolha:** léxico fixo, tokenização por `split()`, comparação case-insensitive.
- **Alternativa:** modelo supervisionado.
- **Por quê:** a regra é dada e determinística. **Limitações:** ver `analise.md`.

## dw / viz
- **Escolha:** `Decimal` para ordenar e somar valores monetários; formatação `:.2f`.
- **Alternativa:** `float`/pandas.
- **Por quê:** evita erros binários de arredondamento nos empates e no `pct_share`. **Limitações:** meio-centavo usa arredondamento "half even" do `Decimal` (como o `format`).

## pipeline
- **Escolha:** chama os módulos dos estágios num diretório temporário e monta o resumo.
- **Alternativa:** chamar `run.sh` por subprocesso. **Por quê:** uma só JVM/sessão Spark (mais rápido), menos pontos de falha. **Limitações:** falha de um estágio aborta o pipeline.

## api
- **Escolha:** `http.server.ThreadingHTTPServer` (stdlib), processo próprio, uma thread por requisição, dados em memória imutável.
- **Alternativas:** Flask+gunicorn, FastAPI+uvicorn.
- **Por quê:** zero dependências extras no container sem rede; leitura de dados imutáveis é segura entre threads; atende concorrência real.
- **Limitações:** sem TLS, autenticação, nem HTTP/2; throughput inferior a um servidor assíncrono; adequado a consulta local.

## Nuvem
- **Bucket via AWS CLI (`null_resource`)** em vez de `aws_s3_bucket` (bloqueado pela SCP); destroy esvazia e remove. Alternativa: módulo de terceiros (ainda usa a mesma API bloqueada). Limitação: recurso não é rastreado pelo estado do Terraform além do gatilho.
- **Glue 4.0, G.1X, 5 workers**: Spark + join broadcast (catálogo pequeno) + escrita Parquet; ver dimensionamento em `aws-lab/nuvem.md`.
- **Gold com 2 tabelas:** `receita_por_categoria` (regra do estágio `sql`) e `funil_por_categoria`.
- **Silver particionada por `event_type`**; quarentena com `motivo` em vez de descarte (auditoria).
