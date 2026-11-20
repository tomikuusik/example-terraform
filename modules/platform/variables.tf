variable "conventions" {
  description = "Decoded config/conventions.yaml."
  type = object({
    permission_sets     = map(list(string))
    standard_groups     = map(string)
    standard_tags       = list(string)
    project_key_pattern = optional(string, "^\\S+$") # regexp every project key must match
  })
}

variable "quality_gates" {
  description = "Slug => decoded config/quality_gates/<slug>.yaml."
  type = map(object({
    name       = string
    is_default = optional(bool, false)
    conditions = optional(list(object({ metric = string, op = string, threshold = string })), [])
    editors    = optional(object({ groups = optional(list(string), []), users = optional(list(string), []) }), {})
  }))

  validation {
    # 0 = a built-in gate ("Sonar way") stays the default.
    condition     = length([for g in var.quality_gates : g if g.is_default]) <= 1
    error_message = "At most one quality gate may have is_default: true."
  }
}

variable "quality_profiles" {
  description = "Language => slug => decoded config/quality_profiles/<lang>/<slug>.yaml."
  type = map(map(object({
    name       = string
    language   = string
    parent     = optional(string)
    is_default = optional(bool, false)
    editors    = optional(object({ groups = optional(list(string), []), users = optional(list(string), []) }), {})
    rules = optional(object({
      activate   = optional(map(object({ severity = optional(string), params = optional(map(string), {}) })), {})
      deactivate = optional(list(string), [])
    }), {})
  })))
}

variable "permission_template_name" {
  description = "Name of the default permission template applied to newly created projects."
  type        = string
}

variable "instance" {
  description = "Decoded config/instance.yaml."
  type = object({
    settings         = optional(map(string), {})
    multi_settings   = optional(map(list(string)), {})      # e.g. sonar.global.exclusions
    field_settings   = optional(map(list(map(string))), {}) # field sets
    secured_settings = optional(list(string), [])           # keys only; values come from var.secured_settings
    new_code_period  = optional(object({ type = string, value = optional(string) }))
    plugins          = optional(list(string), [])
  })
  default = {}
}

variable "instance_settings" {
  description = "Environment-specific global sonar.* settings; win over config/instance.yaml."
  type        = map(string)
  default     = {}
}

variable "secured_settings" {
  description = "Values of the secured settings listed in config/instance.yaml (from TF_VAR_secured_settings)."
  type        = map(string)
  default     = {}
  sensitive   = true
}

variable "custom_rules" {
  description = "Custom rule key => decoded config/rules/<key>.yaml."
  type = map(object({
    name                 = string
    template_key         = string
    markdown_description = string
    severity             = optional(string)
    type                 = optional(string)
    status               = optional(string)
    params               = optional(map(string), {})
  }))
  default = {}

  validation {
    condition     = alltrue([for k in keys(var.custom_rules) : can(regex("^[a-z0-9_]+$", k))])
    error_message = "Custom rule keys (file names in config/rules/) may only contain a-z, 0-9 and _."
  }
}

variable "alm" {
  description = "GitHub integration key => decoded config/alm/<key>.yaml."
  type = map(object({
    url       = string
    app_id    = string
    client_id = string
  }))
  default = {}
}

variable "alm_secrets" {
  description = "GitHub integration key => secrets (from TF_VAR_alm_secrets)."
  type = map(object({
    client_secret  = string
    private_key    = string
    webhook_secret = optional(string)
  }))
  default   = {}
  sensitive = true
}
