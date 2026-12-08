#!/usr/bin/env bash
# Uso: aws-lab/scripts/rodar.sh <bucket> <volume>   (executa: dados -> upload raw -> job -> crawler)
set -euo pipefail
BUCKET="$1"; VOLUME="${2:-5000000}"
cd "$(dirname "$0")/../.."
python gerar_dados.py --modo escala --seed 42 --volume "$VOLUME" --saida aws-lab/data/escala
aws s3 sync aws-lab/data/escala "s3://$BUCKET/raw/"
aws s3 ls "s3://$BUCKET/raw/" --recursive --human-readable --summarize
RUN=$(aws glue start-job-run --job-name mercadofacil-etl --query JobRunId --output text)
while true; do
  S=$(aws glue get-job-run --job-name mercadofacil-etl --run-id "$RUN" --query JobRun.JobRunState --output text)
  echo "$(date -u +%FT%TZ) job=$S"; case "$S" in SUCCEEDED) break;; FAILED|ERROR|TIMEOUT|STOPPED) exit 1;; esac; sleep 20
done
aws glue start-crawler --name mercadofacil-gold-crawler
until [ "$(aws glue get-crawler --name mercadofacil-gold-crawler --query Crawler.State --output text)" = "READY" ]; do sleep 15; done
echo "crawler concluído"
