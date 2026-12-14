variable "alm" {
  type        = map(object({ managed = optional(bool, true), url = optional(string), app_id = optional(string), client_id = optional(string) }))
  description = "GitHub integration key => { managed, url, app_id, client_id } (secrets: alm_secrets); managed = false: key-only, bindings may still name it."
  default     = {}
}

variable "alm_secrets" {
  type        = any
  description = "GitHub integration secrets per alm key: client_secret, private_key, webhook_secret. Set via TF_VAR_alm_secrets (JSON) or secrets.enc.json."
  default     = {}
  sensitive   = true
}

variable "field_settings" {
  type        = map(list(map(string)))
  description = "Field-set global settings, key => list of { field = value }."
  default     = {}
}

variable "multi_settings" {
  type        = map(list(string))
  description = "Multi-value global settings, key => values."
  default     = {}
}

variable "new_code_period" {
  type        = object({ type = string, value = optional(string) })
  description = "The instance's new-code period; unset: not managed."
  default     = null
}

variable "permission_sets" {
  type        = map(list(string))
  description = "Permission set name => project permissions."
  default     = {}
}

variable "permission_template_name" {
  type        = string
  description = "Name of the instance's default project permission template."
  default     = "Default template"
  nullable    = false
}

variable "project_key_pattern" {
  type        = string
  description = "Regex every project key matches."
  default     = "^[A-Za-z0-9_.:-]+$"
  nullable    = false
}

variable "secured_setting_keys" {
  type        = list(string)
  description = "Keys of the secured global settings; their values: secured_settings."
  default     = []
  nullable    = false
}

variable "secured_settings" {
  type        = map(string)
  description = "Values for the keys in secured_setting_keys. Set via TF_VAR_secured_settings (JSON) or secrets.enc.json."
  default     = {}
  sensitive   = true
}

variable "settings" {
  type        = map(string)
  description = "Global settings, key => value (the instance's URL and sonar.auth.* included)."
  default     = {}
}

variable "sonar_host" {
  type        = string
  description = "URL of the SonarQube instance OpenTofu connects to."
  nullable    = false
}

variable "standard_groups" {
  type        = map(string)
  description = "Group => permission set: on every project, and the default permission template."
  default     = {}
}

variable "standard_tags" {
  type        = list(string)
  description = "Tags every project carries."
  default     = []
  nullable    = false
}

variable "unmanaged" {
  type        = map(object({ name = string, visibility = string }))
  description = "Project key => { name, visibility } of the projects not onboarded yet: the catch-all (unmanaged.tf) imports and holds them. Written to unmanaged.auto.tfvars.json by the bootstrap's generate and sonar-iac promote."
  default     = {}
  nullable    = false
}
