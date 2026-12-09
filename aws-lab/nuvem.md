# Nuvem (AWS Academy Learner Lab, us-east-1)

## 1. Reprodução
```bash
# 0) credenciais: Learner Lab → AWS Details → Show; cole em ~/.aws/credentials (nunca versione)
aws sts get-caller-identity                              # evidência 1
cd aws-lab/infra && cp terraform.tfvars.example terraform.tfvars   # edite ARN da LabRole e bucket
terraform init && terraform fmt -check && terraform validate && terraform plan
terraform apply -auto-approve                            # evidência 2
cd ../..
# 1ª rodada com volume pequeno, depois completo (5 000 000)
aws-lab/scripts/rodar.sh <bucket> 50000                  # gera dados, sobe raw, roda job e crawler
aws-lab/scripts/rodar.sh <bucket> 5000000                # evidências 3 e 4
aws-lab/scripts/athena.sh <bucket> "SELECT * FROM receita_por_categoria ORDER BY revenue DESC"   # evidência 5
cd aws-lab/infra && terraform destroy -auto-approve      # evidência 6 (ao fim de CADA sessão)
```
Execução local do job (sem AWS):
```bash
python gerar_dados.py --modo escala --seed 42 --volume 50000 --saida aws-lab/data/pequeno
python aws-lab/job/etl_job.py --input aws-lab/data/pequeno --output /tmp/lake
```

**Restrições do Lab previstas:** (a) criação do bucket por meio de `aws s3api` via `null_resource`/`local-exec`, como alternativa a possíveis restrições de SCP; (b) utilização da `LabRole` passada por ARN, sem criação de novas roles IAM; (c) execução inicial com volume reduzido e `terraform destroy` ao final de cada sessão.

**Limitação encontrada:** problemas de acesso às credenciais do AWS Academy Learner Lab impediram a execução da infraestrutura em nuvem. Como alternativa, foram gerados 5 milhões de eventos localmente e validadas as regras da camada Silver utilizando Docker e PySpark. As estratégias previstas para contornar as demais restrições do Lab não puderam ser verificadas na AWS.

## 2. Custo e dimensionamento

**Glue:** G.1X (1 DPU = 4 vCPU/16 GB), 5 workers, Glue 4.0. A configuração foi escolhida considerando as operações de join e agregação do processamento ETL e o volume de 5 milhões de eventos (623,65 MiB no arquivo de eventos). Para volumes maiores, prevê-se o aumento da quantidade de workers conforme a necessidade de processamento.

O tempo de execução e o desempenho dessa configuração não foram aferidos na AWS devido aos problemas de acesso ao Learner Lab.

**Cenário:** 4 bases × 1 TB = 4 TB raw.

**Premissas para estimativa:**

- Reprocessamento completo uma vez por mês.
- Parquet + Snappy reduzindo a camada Silver para aproximadamente 30% do volume raw.
- Camada Gold inferior a 1 GB.
- Throughput estimado de 40 GB/DPU-hora, não validado experimentalmente.
- Crawler executado uma vez por mês.
- 100 consultas mensais na Gold e 20 na Silver.
- Retenção de um mês.

| Item | Cálculo | US$/mês |
|---|---|---:|
| S3 raw | 4.096 GB × 0,023 | 94,21 |
| S3 silver (+quarentena, gold) | ≈1.230 GB × 0,023 | 28,29 |
| Glue ETL | 4.096 GB ÷ 40 = 102,4 DPU-h × 0,44 | 45,06 |
| Glue crawler | 2 DPU × 0,5 h × 0,44 | 0,44 |
| Data Catalog | Dentro dos limites gratuitos considerados | 0,00 |
| Athena (gold) | 100 × 0,0001 TB × 5 | 0,05 |
| Athena (silver) | 20 × 0,12 TB × 5 | 12,00 |
| S3 requests (PUT) | ≈32 mil × 0,005/1000 | 0,16 |
| **Total estimado** | | **180,21** |

**Referências de preços (us-east-1):**

- [AWS Glue](https://aws.amazon.com/glue/pricing/).
- [Amazon S3](https://aws.amazon.com/s3/pricing/).
- [Amazon Athena](https://aws.amazon.com/athena/pricing/).

Referências revisadas em 09/12/2026.

**O que domina:** o armazenamento representa aproximadamente 68% do custo mensal estimado, sobretudo na camada Raw, seguido pelo processamento ETL.

**Reduções de custo:** aplicar políticas de ciclo de vida aos dados, utilizar compressão, particionar a camada Silver para reduzir os bytes escaneados, realizar processamento incremental, avaliar o uso de Glue Flex e priorizar consultas à camada Gold.

**Limitações da estimativa:** os valores são projeções baseadas nas tarifas de referência e nas premissas adotadas. O tempo de processamento, a taxa de compressão e os custos efetivos não foram aferidos na AWS. A estimativa também não contempla todos os possíveis custos adicionais, como transferência de dados, logs e outras requisições.

## 3. Organização física dos dados (Athena)

Comparação prevista para a mesma tabela (`events` da Silver) em duas organizações físicas: **(A)** JSONL sem partição e **(B)** Parquet particionado por `event_type`.

Consulta utilizada para a comparação:

```sql
SELECT SUM(price) FROM events WHERE event_type='purchase';
```

| Organização | Dados escaneados | Tempo |
|---|---|---|
| A – JSONL, sem partição | Não aferido | Não aferido |
| B – Parquet + partição | Não aferido | Não aferido |

**Análise:** o Parquet utiliza armazenamento colunar, permitindo a leitura apenas das colunas necessárias para a consulta, além de oferecer compressão. O particionamento por `event_type` permite aplicar *partition pruning*, restringindo a leitura à partição `purchase`.

Já o JSONL sem particionamento exige a leitura dos registros para identificar aqueles que atendem à condição da consulta.

Como o Athena cobra pelo volume de dados escaneados, espera-se que a organização em Parquet particionado apresente menor custo e melhor desempenho.

**Limitação:** a comparação experimental não foi realizada devido aos problemas de acesso ao AWS Academy Learner Lab. Portanto, os benefícios apresentados são fundamentados nas características dos formatos, sem medições práticas no Athena.

## 4. IAM de menor privilégio (produção; nada criado no Lab)

Role do Glue, com relação de confiança em `glue.amazonaws.com`:

- `s3:ListBucket` no ARN do bucket, limitado aos prefixos necessários por meio da condição `s3:prefix`.
- `s3:GetObject` nos objetos de `raw/` e `scripts/`, permitindo somente leitura.
- `s3:PutObject`, `s3:GetObject` e `s3:DeleteObject` nos prefixos `silver/`, `gold/` e `quarentena/`, conforme a necessidade do processamento.
- `glue:GetDatabase`, `glue:GetTable`, `glue:CreateTable`, `glue:UpdateTable`, `glue:GetPartitions` e `glue:BatchCreatePartition`, limitados aos recursos necessários do Data Catalog.
- `logs:CreateLogGroup`, `logs:CreateLogStream` e `logs:PutLogEvents` para os logs do Glue.
- Criptografia SSE-KMS, com permissões `kms:Decrypt` e `kms:GenerateDataKey` restritas à chave do projeto.
- Sem permissões administrativas amplas, como `s3:*` e `iam:*`.

**Analistas:** role separada, com permissões específicas para execução e consulta de resultados no Athena, leitura dos metadados necessários no Data Catalog e acesso somente aos dados da camada Gold e ao local autorizado de armazenamento dos resultados das consultas.

**Limitação:** essas permissões representam uma proposta de segurança para produção. Não foram implementadas nem validadas no Learner Lab, onde estava prevista a utilização da LabRole existente.