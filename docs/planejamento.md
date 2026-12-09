# Planejamento – plataforma de dados da MercadoFacil

> Escrito antes da implementação (ver histórico de commits). Última seção registra revisões.

## Problema de negócio
A MercadoFacil precisa saber **quais categorias geram receita**, **onde o funil (view → carrinho → compra) perde clientes** e **como os clientes avaliam os produtos**, hoje espalhados em eventos, catálogo e reviews. O volume de eventos cresce além do que um script único processa com conforto.

## Objetivos (mensuráveis)
1. Pipeline reproduzível: 11 estágios via `./run.sh`, todos com código de saída 0 sobre a amostra.
2. Receita por categoria do dataset em escala (5 M de eventos) calculada em ≤ 15 min no Glue.
3. ≥ 99% dos registros inválidos identificados e enviados à quarentena com motivo.
4. API local respondendo `/health` em ≤ 30 s e `/top-categorias` em < 100 ms.
5. Custo estimado de ponta a ponta para 1 TB por base documentado.

## Dados e fontes
`events` (5 campos de comportamento), `products` (catálogo), `reviews` (texto + nota), `titles.txt`, `features.parquet` (derivado). Gerados por `gerar_dados.py` (seed 42). Detalhes e números em `fundamentos.md`.

## Ferramentas de Big Data (e por quê)
| Ferramenta | Uso | Motivo |
|---|---|---|
| MapReduce (Python) | wordcount | demonstrar o paradigma split/map/shuffle/reduce explicitamente |
| Spark Structured Streaming | stream | consumo incremental com estado agregado, mesma engine do restante |
| Documentos (modelo NoSQL) | nosql | catálogo heterogêneo e consultas por produto |
| Spark RDD / SQL | rdd, sql | baixo nível vs. estruturado, conforme o tema |
| scikit-learn | ml | dataset tabular pequeno; árvore reproduzível |
| Glue + S3 + Athena | nuvem | serverless Spark, armazenamento barato, SQL sob demanda |
| Terraform | infra | recriável e destrutível a cada sessão do Lab |

## Arquitetura
![arquitetura](img/arquitetura.png)

Fonte do desenho: `scripts/arquitetura.py`. Decisões: (1) camadas raw/silver/gold para preservar o original, validar e servir; (2) quarentena em vez de descarte, para auditoria; (3) o mesmo código PySpark roda local e no Glue, permitindo testar sem AWS; (4) a API só lê CSV/JSON gerados, sem acesso a dados brutos; (5) local e nuvem separados porque a nuvem é efêmera (Learner Lab).

## Riscos
| Risco | Mitigação |
|---|---|
| Sessão do Lab expira / SCP bloqueia ação | rodar com volume pequeno antes; `destroy` a cada sessão; nota base não depende da AWS |
| Divergência de arredondamento nas saídas | formatação única `f"{x:.2f}"`, testes com casos de empate |
| Ambiente da correção ≠ local | Dockerfile único, testes dentro do container |
| Vazamento de rótulo no ML | excluir `event_type_idx` (ver `analise.md`) |
| Credenciais versionadas | `.gitignore`, `tfvars` fora do git |

## Cronograma
| Etapa | Entrega |
|---|---|
| 1 | planejamento, Dockerfile, run.sh, CLI |
| 2 | wordcount, stream, nosql, rdd, sql |
| 3 | ml, nlp, dw, viz, pipeline, api + testes |
| 4 | Terraform, job, execução local do job |
| 5 | execução no Lab, evidências, destroy |
| 6 | documentação final e revisão da arquitetura |

## Revisão ao fim do projeto

Durante o desenvolvimento, a validação do projeto foi adaptada para o ambiente local devido a problemas de acesso às credenciais do AWS Learner Lab.

A infraestrutura e o processamento ETL foram implementados, porém a execução em nuvem não pôde ser realizada.

Como alternativa, foram realizados testes locais utilizando Docker e PySpark, incluindo:

- Geração de 5 milhões de eventos com a seed 42.
- Validação da camada Silver na amostra e nos dados em escala, sem registros rejeitados.
- Levantamento das métricas de volume, velocidade e veracidade.
- Cálculos teóricos de armazenamento e replicação no HDFS.
- Geração de gráficos e análise dos resultados da amostra.

A principal adaptação foi no ambiente de execução e validação. A infraestrutura prevista para a AWS permanece implementada, mas seu funcionamento em nuvem, desempenho e custos reais não foram aferidos.
