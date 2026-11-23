variable "conventions" {
  description = "platform/conventions.tf (via modules/stack)."
  type = object({
    permission_sets     = map(list(string))
    standard_groups     = map(string)
    standard_tags       = list(string)
    project_key_pattern = optional(string, "^\\S+$") # regexp every project key must match
  })

  validation {
    # SonarQube 26.11 also lists architectureadmin, but its permissions API never grants it.
    condition     = alltrue([for p in flatten(values(var.conventions.permission_sets)) : contains(["admin", "codeviewer", "issueadmin", "scan", "securityhotspotadmin", "user"], p)])
    error_message = "permission_sets may only use admin, codeviewer, issueadmin, scan, securityhotspotadmin, user."
  }
  validation {
    condition     = alltrue([for set in values(var.conventions.standard_groups) : contains(keys(var.conventions.permission_sets), set)])
    error_message = "standard_groups must name permission sets from permission_sets."
  }
}

variable "quality_gates" {
  description = "Slug => decoded config/quality_gates/<slug>.yaml."
  type = map(object({
    name       = string
    is_default = optional(bool, false)
    conditions = optional(list(object({ metric = string, op = string, threshold = string })), [])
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
  })))
}

variable "permission_template_name" {
  description = "Name of the default permission template applied to newly created projects."
  type        = string
}

variable "instance" {
  description = "platform/instance.tf after the environment's overlay (modules/stack)."
  type = object({
    settings         = optional(map(string), {})
    multi_settings   = optional(map(list(string)), {})      # e.g. sonar.global.exclusions
    field_settings   = optional(map(list(map(string))), {}) # field sets
    secured_settings = optional(list(string), [])           # keys only; values come from var.secured_settings
    new_code_period  = optional(object({ type = string, value = optional(string) }))
  })
  default = {}

  validation {
    condition = alltrue([for k in concat(keys(var.instance.settings), keys(var.instance.multi_settings), keys(var.instance.field_settings)) :
    can(regex("^(sonar|provisioning)\\.", k))])
    error_message = "Global setting keys must start with sonar. or provisioning."
  }
  validation {
    # api/settings/set (the provider) refuses it: "use the API v2".
    condition     = !contains(keys(var.instance.settings), "sonar.multi-quality-mode.enabled")
    error_message = "sonar.multi-quality-mode.enabled (MQR mode) can only be set through API v2: set it in the UI."
  }
  validation {
    condition     = alltrue([for k in var.instance.secured_settings : endswith(k, ".secured")])
    error_message = "secured_settings lists keys ending in .secured."
  }
}

variable "secured_settings" {
  description = "Values of the secured settings listed in the instance data (from TF_VAR_secured_settings)."
  type        = map(string)
  default     = {}
  sensitive   = true
}

variable "alm" {
  description = "GitHub integration key => { url, app_id, client_id }, or { managed = false } for one OpenTofu leaves alone (platform/alm.tf after the overlay)."
  type = map(object({
    managed   = optional(bool, true)
    url       = optional(string)
    app_id    = optional(string)
    client_id = optional(string)
  }))
  default = {}
  validation {
    condition     = alltrue([for v in var.alm : v.managed ? v.url != null && v.app_id != null && v.client_id != null : v.url == null && v.app_id == null && v.client_id == null])
    error_message = "A GitHub integration has url, app_id and client_id, or only managed = false."
  }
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
