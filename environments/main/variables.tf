variable "sonar_host" {
  description = "SonarQube URL. Set via TF_VAR_sonar_host."
  type        = string
}

variable "sonar_token" {
  description = "SonarQube admin token. Set via TF_VAR_sonar_token."
  type        = string
  sensitive   = true
}

variable "edition" {
  description = "SonarQube edition: community, developer, enterprise or datacenter (checked in modules/stack)."
  type        = string
  default     = "community"
}

variable "permission_template_name" {
  description = "Name of the instance's default project permission template (written to terraform.auto.tfvars.json by bootstrap/generate/config/)."
  type        = string
}

variable "secured_settings" {
  description = "Values for the secured settings listed in platform/instance.tf. Set via TF_VAR_secured_settings (JSON)."
  type        = map(string)
  default     = {}
  sensitive   = true
}

variable "alm_secrets" {
  description = "GitHub integration secrets per platform/alm.tf key: client_secret, private_key, webhook_secret. Set via TF_VAR_alm_secrets (JSON)."
  type        = any
  default     = {}
  sensitive   = true
}
