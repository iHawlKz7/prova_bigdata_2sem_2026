locals {
  job_script_key = "scripts/etl_job.py"
}

# aws_s3_bucket é bloqueado por SCP no Learner Lab (ver aws-lab/nuvem.md).
# Alternativa: AWS CLI via local-exec, com destroy que esvazia e remove o bucket.
resource "null_resource" "bucket" {
  triggers = {
    bucket = var.bucket_name
    region = var.region
  }

  provisioner "local-exec" {
    command = <<-EOT
      set -e
      aws s3api head-bucket --bucket ${self.triggers.bucket} 2>/dev/null || \
        aws s3api create-bucket --bucket ${self.triggers.bucket} --region ${self.triggers.region}
      aws s3api put-public-access-block --bucket ${self.triggers.bucket} \
        --public-access-block-configuration BlockPublicAcls=true,IgnorePublicAcls=true,BlockPublicPolicy=true,RestrictPublicBuckets=true
    EOT
  }

  provisioner "local-exec" {
    when    = destroy
    command = <<-EOT
      aws s3 rm s3://${self.triggers.bucket} --recursive || true
      aws s3api delete-bucket --bucket ${self.triggers.bucket} --region ${self.triggers.region}
    EOT
  }
}

resource "null_resource" "job_script" {
  depends_on = [null_resource.bucket]

  triggers = {
    script_hash = filesha256("${path.module}/../job/etl_job.py")
  }

  provisioner "local-exec" {
    command = "aws s3 cp ${path.module}/../job/etl_job.py s3://${var.bucket_name}/${local.job_script_key}"
  }
}

resource "aws_glue_catalog_database" "gold" {
  name = "${var.project}_gold"
}

resource "aws_glue_job" "etl" {
  name              = "${var.project}-etl"
  role_arn          = var.lab_role_arn
  glue_version      = "4.0"
  worker_type       = var.glue_worker_type
  number_of_workers = var.glue_workers
  timeout           = 60

  command {
    name            = "glueetl"
    script_location = "s3://${var.bucket_name}/${local.job_script_key}"
    python_version  = "3"
  }

  default_arguments = {
    "--input"                            = "s3://${var.bucket_name}/raw"
    "--output"                           = "s3://${var.bucket_name}"
    "--job-language"                     = "python"
    "--enable-continuous-cloudwatch-log" = "true"
  }

  depends_on = [null_resource.job_script]
}

resource "aws_glue_crawler" "gold" {
  name          = "${var.project}-gold-crawler"
  database_name = aws_glue_catalog_database.gold.name
  role          = var.lab_role_arn

  s3_target {
    path = "s3://${var.bucket_name}/gold/"
  }

  depends_on = [null_resource.bucket]
}
