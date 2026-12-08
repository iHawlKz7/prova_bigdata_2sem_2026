variable "region" {
  description = "Região (o Learner Lab só permite us-east-1)."
  type        = string
  default     = "us-east-1"
}

variable "lab_role_arn" {
  description = "ARN da LabRole do Learner Lab (arn:aws:iam::<conta>:role/LabRole). Não versionar o valor real."
  type        = string
}

variable "bucket_name" {
  description = "Nome globalmente único do bucket do data lake."
  type        = string
}

variable "project" {
  description = "Prefixo dos recursos Glue."
  type        = string
  default     = "mercadofacil"
}

variable "glue_workers" {
  description = "Número de workers do Glue Job."
  type        = number
  default     = 5
}

variable "glue_worker_type" {
  description = "Tipo de worker do Glue Job."
  type        = string
  default     = "G.1X"
}
