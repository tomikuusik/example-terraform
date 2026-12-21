variable "adopt" {
  type = object({
    quality_gates        = optional(set(string), [])
    quality_profiles     = optional(map(string), {})
    permission_templates = optional(map(string), {})
    portfolios           = optional(set(string), [])
  })
  description = "What exists on this instance and is imported when the data holds it: gate names, <language>/<name> => profile key, template name => template ID, portfolio keys. Written by the bootstrap (adopt.auto.tfvars.json)."
  default     = {}
  nullable    = false
}

variable "github_secrets" {
  type = map(object({
    client_secret  = string
    private_key    = string
    webhook_secret = optional(string)
  }))
  description = "GitHub integration key => client_secret, private_key, webhook_secret (TF_VAR_github_secrets)."
  default     = {}
  sensitive   = true
  nullable    = false
}

variable "secured_setting_values" {
  type        = map(string)
  description = "Secured setting key => value, for the keys of secured_settings in the data (TF_VAR_secured_setting_values)."
  default     = {}
  sensitive   = true
  nullable    = false
}

variable "sonar_host" {
  type        = string
  description = "URL of the test instance."
  default     = "https://sonarqube-test.example.com"
  nullable    = false
}
