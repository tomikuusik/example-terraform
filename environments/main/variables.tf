
variable "base_file" {
  description = "The shared base, relative to this root (only tests change it)."
  type        = string
  default     = "../base.tfvars.json"
}

variable "sonar_host" {
  description = "URL OpenTofu connects to: this root's own (required; the base holds none)."
  type        = string
  default     = null
}

variable "permission_template_name" {
  description = "Name of the instance's default project permission template."
  type        = string
  default     = null
}

variable "permission_sets" {
  description = "Permission set name => project permissions."
  type        = map(list(string))
  default     = {}
}

variable "standard_groups" {
  description = "Group => permission set: on every project, and the default permission template."
  type        = map(string)
  default     = {}
}

variable "standard_tags" {
  description = "Tags every project carries."
  type        = list(string)
  default     = null
}

variable "project_key_pattern" {
  description = "Regex every project key matches."
  type        = string
  default     = null
}

variable "settings" {
  description = "Global settings, key => value (the instance's URL and sonar.auth.* included)."
  type        = map(string)
  default     = {}
}

variable "multi_settings" {
  description = "Multi-value global settings, key => values."
  type        = map(list(string))
  default     = {}
}

variable "field_settings" {
  description = "Field-set global settings, key => list of { field = value }."
  type        = map(list(map(string)))
  default     = {}
}

variable "secured_setting_keys" {
  description = "Keys of the secured global settings; their values: secured_settings."
  type        = list(string)
  default     = null
}

variable "new_code_period" {
  description = "The instance's new-code period; unset: the base's; { type = \"NONE\" }: not managed, whatever the base says."
  type        = object({ type = string, value = optional(string) })
  default     = null
}

variable "alm" {
  description = "GitHub integration key => { managed, url, app_id, client_id } (secrets: alm_secrets); managed = false: key-only, bindings may still name it."
  type        = map(object({ managed = optional(bool, true), url = optional(string), app_id = optional(string), client_id = optional(string) }))
  default     = {}
}

variable "secured_settings" {
  description = "Values for the keys in secured_setting_keys. Set via TF_VAR_secured_settings (JSON) or secrets.enc.json."
  type        = map(string)
  default     = {}
  sensitive   = true
}

variable "alm_secrets" {
  description = "GitHub integration secrets per alm key: client_secret, private_key, webhook_secret. Set via TF_VAR_alm_secrets (JSON) or secrets.enc.json."
  type        = any
  default     = {}
  sensitive   = true
}

variable "unmanaged" {
  description = "Project key => { name, visibility } of the projects not onboarded yet: the catch-all (unmanaged.tf) imports and holds them. Written to unmanaged.auto.tfvars.json by the bootstrap's generate and sonar-iac promote."
  type        = map(object({ name = string, visibility = string }))
  default     = {}
  nullable    = false
}

variable "unmanaged_rules" {
  description = "What every project of the catch-all gets: a guide link, group => project permissions, a quality gate name. Unset: not managed."
  type = object({
    link              = optional(object({ name = string, url = string }))
    group_permissions = optional(map(set(string)), {})
    quality_gate      = optional(string)
  })
  default  = {}
  nullable = false
}
