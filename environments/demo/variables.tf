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
  description = "DEMO ONLY: users to create (real setups get them from SSO)."
  type        = list(string)
  default     = []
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
