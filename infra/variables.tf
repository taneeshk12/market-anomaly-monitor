variable "region" {
  description = "AWS region. Everything is created in this one region."
  type        = string
  default     = "eu-central-1"
}

variable "name" {
  description = "Name used for all resources."
  type        = string
  default     = "market-anomaly-monitor"
}

variable "image_tag" {
  description = "Tag of the image in ECR that the daily task runs."
  type        = string
  default     = "latest"
}

variable "cpu_architecture" {
  description = "ARM64 (images built on an Apple Silicon Mac) or X86_64 (images built by GitHub Actions)."
  type        = string
  default     = "ARM64"

  validation {
    condition     = contains(["ARM64", "X86_64"], var.cpu_architecture)
    error_message = "Use ARM64 or X86_64."
  }
}

variable "start_date" {
  description = "First day of history."
  type        = string
  default     = "2020-01-01"
}

variable "schedule" {
  description = "When the daily task starts, in Frankfurt time."
  type        = string
  default     = "cron(0 18 * * ? *)"
}

variable "alert_email" {
  description = "Address for failure alerts. Set TF_VAR_alert_email instead of writing it into a file."
  type        = string
  default     = null
}

variable "github_repository" {
  description = "owner/name of the GitHub repository whose workflow may push images."
  type        = string
  default     = "taneeshk12/market-anomaly-monitor"
}
