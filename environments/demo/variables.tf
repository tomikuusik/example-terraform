variable "sonar_host" {
  description = "SonarQube URL. Set via TF_VAR_sonar_host (mise loads it from .env)."
  type        = string
}

variable "sonar_token" {
  description = "SonarQube admin token. Set via TF_VAR_sonar_token (mise loads it from .env)."
  type        = string
  sensitive   = true
}

variable "demo_groups" {
  description = "DEMO ONLY: extra groups to create (real setups get them from AD/SCIM)."
  type        = list(string)
  default     = []
}

variable "demo_users" {
  description = "DEMO ONLY: users to create (real setups get them from SSO) - see modules/platform for the shape."
  type        = any
  default     = {}
}

variable "instance_settings" {
  description = "Global sonar.* settings."
  type        = map(string)
  default     = {}
}

variable "demo_service_account" {
  description = "DEMO ONLY: login (+ standard group) OpenTofu runs as."
  type = object({
    login = string
    group = string
  })
  default = null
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

variable "secured_settings" {
  description = "Values for the secured settings listed in config/instance.yaml. Set via TF_VAR_secured_settings (JSON) in .env."
  type        = map(string)
  default     = {}
  sensitive   = true
}

variable "alm_secrets" {
  description = "Secrets per config/alm/<key>.yaml. Set via TF_VAR_alm_secrets (JSON) in .env."
  type        = any
  default     = {}
  sensitive   = true
}
