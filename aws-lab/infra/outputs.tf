output "bucket_name" {
  description = "Bucket do data lake."
  value       = var.bucket_name
}

output "glue_job_name" {
  description = "Nome do Glue Job."
  value       = aws_glue_job.etl.name
}

output "glue_crawler_name" {
  description = "Nome do crawler da camada gold."
  value       = aws_glue_crawler.gold.name
}

output "glue_database" {
  description = "Banco no catálogo (consultar no Athena)."
  value       = aws_glue_catalog_database.gold.name
}
