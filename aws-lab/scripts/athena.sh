#!/usr/bin/env bash
# Uso: aws-lab/scripts/athena.sh <bucket> "<SQL>"
set -euo pipefail
BUCKET="$1"; SQL="$2"
QID=$(aws athena start-query-execution --query-string "$SQL" \
  --query-execution-context Database=mercadofacil_gold \
  --result-configuration OutputLocation="s3://$BUCKET/athena-results/" --query QueryExecutionId --output text)
until [ "$(aws athena get-query-execution --query-execution-id "$QID" --query QueryExecution.Status.State --output text)" != "RUNNING" ] && \
      [ "$(aws athena get-query-execution --query-execution-id "$QID" --query QueryExecution.Status.State --output text)" != "QUEUED" ]; do sleep 2; done
aws athena get-query-execution --query-execution-id "$QID" \
  --query 'QueryExecution.[Status.State,Statistics.DataScannedInBytes,Statistics.TotalExecutionTimeInMillis]' --output text
aws athena get-query-results --query-execution-id "$QID" --output text
