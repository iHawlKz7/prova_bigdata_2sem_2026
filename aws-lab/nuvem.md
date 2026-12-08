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

**Restrições do Lab contornadas:** (a) `aws_s3_bucket` bloqueado por SCP → bucket criado com `aws s3api` via `null_resource`/`local-exec` (create + public-access-block; destroy esvazia e remove); (b) sem criação de IAM → `LabRole` passada por ARN; (c) sessão de ~4 h → volume pequeno primeiro e `destroy` a cada sessão. <CONFIRMAR e ajustar com o que realmente falhou no seu Lab.>

## 2. Custo e dimensionamento
**Glue:** G.1X (1 DPU = 4 vCPU/16 GB), 5 workers, Glue 4.0. Job é CPU/shuffle-bound (join broadcast + agregações simples); G.1X é o tipo de menor custo por DPU que atende, e 5 workers dão paralelismo suficiente para 5 M de eventos (~0,7 GB) sem pagar partida de cluster grande. Para 1 TB, escalar o nº de workers (a ~linear) mantendo o tipo. <Substitua pelo tempo medido do seu run.>

**Cenário:** 4 bases × 1 TB = 4 TB raw. **Premissas:** reprocessamento completo 1×/mês; Parquet+Snappy reduz a silver para ≈30% do raw (1,2 TB); gold < 1 GB; throughput do job ≈ 40 GB/DPU-hora (extrapolar do seu run: `GB processados ÷ (DPUs × horas)`); crawler 1×/mês; consultas Athena: 100/mês na gold (0,1 GB) e 20/mês na silver lendo ~10% (colunas+partição); retenção 1 mês.

| Item | Cálculo | US$/mês |
|---|---|---:|
| S3 raw | 4.096 GB × 0,023 | 94,21 |
| S3 silver (+quarentena, gold) | ≈1.230 GB × 0,023 | 28,29 |
| Glue ETL | 4.096 GB ÷ 40 = 102,4 DPU-h × 0,44 | 45,06 |
| Glue crawler | 2 DPU × 0,5 h × 0,44 | 0,44 |
| Data Catalog | < 1 M objetos | 0,00 |
| Athena (gold) | 100 × 0,0001 TB × 5 | 0,05 |
| Athena (silver) | 20 × 0,12 TB × 5 | 12,00 |
| S3 requests (PUT) | ≈32 mil × 0,005/1000 | 0,16 |
| **Total** | | **≈ 180,21** |

**Preços (us-east-1):** Glue US$ 0,44/DPU-hora, crawler idem (mínimo 10 min), Catálogo grátis até 1 M de objetos — fonte: aws.amazon.com/glue/pricing, consultado em 04/12/2026. S3 Standard US$ 0,023/GB-mês (aws.amazon.com/s3/pricing) e Athena US$ 5,00/TB varrido (aws.amazon.com/athena/pricing): valores de lista da AWS; <CONFIRMAR nas páginas e anotar a data da consulta antes de entregar>.

**O que domina:** armazenamento (≈68%), sobretudo o raw; depois consultas na silver. **Reduções:** ciclo de vida do raw (Glacier/Intelligent-Tiering após N dias, ~US$ 0,004/GB no Glacier Instant), comprimir raw (Parquet/gzip), particionar silver por data para reduzir bytes escaneados, processar de forma incremental, usar Flex execution (menor DPU-hora) e consultar quase sempre a gold.

## 3. Organização física dos dados (Athena)
Mesma tabela (`events` da silver) em duas organizações: **(A)** JSONL sem partição; **(B)** Parquet particionado por `event_type`. Query: `SELECT SUM(price) FROM events WHERE event_type='purchase'`.

| Organização | Dados escaneados | Tempo |
|---|---:|---:|
| A – JSONL, sem partição | <…> | <…> |
| B – Parquet + partição | <…> | <…> |

Por que difere: Parquet é colunar (lê só `price`, não as 6 colunas), comprime melhor e guarda estatísticas; a partição por `event_type` permite *partition pruning* (só lê a pasta `purchase`). JSONL força ler todo o texto de todas as linhas. Como o Athena cobra por byte escaneado, B é também mais barato. <PREENCHER com os números do console.>

## 4. IAM de menor privilégio (produção; nada criado no Lab)
Role do Glue, confiança em `glue.amazonaws.com`:
- `s3:GetObject`, `s3:ListBucket` em `arn:aws:s3:::<bucket>/raw/*` (somente leitura);
- `s3:PutObject`, `s3:GetObject`, `s3:DeleteObject` em `.../silver/*`, `.../gold/*`, `.../quarentena/*`;
- `s3:GetObject` em `.../scripts/*`;
- `glue:GetDatabase`, `glue:GetTable`, `glue:CreateTable`, `glue:UpdateTable`, `glue:GetPartitions`, `glue:BatchCreatePartition` restritos ao banco `mercadofacil_gold`;
- `logs:CreateLogGroup`, `logs:CreateLogStream`, `logs:PutLogEvents` em `/aws-glue/*`;
- sem `s3:*`, sem `iam:*`, sem acesso a outros buckets; criptografia (SSE-KMS) com `kms:Decrypt/GenerateDataKey` só na chave do projeto. Analistas: role separada com `athena:*Query*` e leitura só em `gold/`.
