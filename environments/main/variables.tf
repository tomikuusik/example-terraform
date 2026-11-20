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
  description = "SonarQube edition: community, developer, enterprise or datacenter. Decides whether applications, portfolios and repository bindings are applied."
  type        = string
  default     = "community"

  validation {
    condition     = contains(["community", "developer", "enterprise", "datacenter"], var.edition)
    error_message = "edition must be community, developer, enterprise or datacenter."
  }
}

variable "permission_template_name" {
  description = "Name of the instance's default project permission template (written to terraform.auto.tfvars.json by bootstrap/generate/config/)."
  type        = string
}

variable "instance_settings" {
  description = "Environment-specific global sonar.* settings (on top of config/instance.yaml)."
  type        = map(string)
  default     = {}
}

variable "secured_settings" {
  description = "Values for the secured settings listed in config/instance.yaml. Set via TF_VAR_secured_settings (JSON)."
  type        = map(string)
  default     = {}
  sensitive   = true
}

variable "alm_secrets" {
  description = "GitHub integration secrets per config/alm/<key>.yaml: client_secret, private_key, webhook_secret. Set via TF_VAR_alm_secrets (JSON)."
  type        = any
  default     = {}
  sensitive   = true
}
