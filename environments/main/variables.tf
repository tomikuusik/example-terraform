variable "sonar_host" {
  description = "URL OpenTofu connects to (terraform.auto.tfvars.json, written by bootstrap/generate/config/)."
  type        = string
}

variable "sonar_token" {
  description = "SonarQube admin token. Set via TF_VAR_sonar_token."
  type        = string
  sensitive   = true
}

variable "permission_template_name" {
  description = "Name of the instance's default project permission template (written to terraform.auto.tfvars.json by bootstrap/generate/config/)."
  type        = string
}

variable "overlay" {
  description = "This instance's changes to the shared platform data (modules/defaults overlay): written to terraform.auto.tfvars.json by bootstrap/generate/config/."
  type        = any
  default     = {}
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
