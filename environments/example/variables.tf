variable "sonar_host" {
  description = "URL OpenTofu connects to: sonar_host in terraform.auto.tfvars.json (not secret)."
  type        = string
}

variable "sonar_token" {
  description = "SonarQube admin token. Set via TF_VAR_sonar_token."
  type        = string
  sensitive   = true
}

variable "permission_template_name" {
  description = "Name of the instance's default project permission template."
  type        = string
  default     = "Default template"
}

variable "secured_settings" {
  description = "Values for the secured settings listed in modules/defaults/variables.tf (instance). Set via TF_VAR_secured_settings (JSON)."
  type        = map(string)
  default     = {}
  sensitive   = true
}

variable "alm_secrets" {
  description = "GitHub integration secrets per modules/defaults/variables.tf (alm) key: client_secret, private_key, webhook_secret. Set via TF_VAR_alm_secrets (JSON)."
  type        = any
  default     = {}
  sensitive   = true
}
