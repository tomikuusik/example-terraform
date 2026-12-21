variable "github_integrations" {
  type = map(object({
    url       = string
    app_id    = string
    client_id = string
  }))
  description = "GitHub integration key => url, app_id, client_id. The key is what a project names in alm."
  default     = {}
  nullable    = false
}

variable "github_secrets" {
  type = map(object({
    client_secret  = string
    private_key    = string
    webhook_secret = optional(string)
  }))
  description = "GitHub integration key => client_secret, private_key, webhook_secret."
  default     = {}
  sensitive   = true
  nullable    = false
}

variable "new_code_period" {
  type = object({
    type  = string
    value = optional(string)
  })
  description = "The default new code definition; null: not managed."
  default     = null
}

variable "permission_templates" {
  type = map(object({
    description         = optional(string)
    project_key_pattern = optional(string)
    default             = optional(bool, false)
    groups              = optional(map(set(string)), {})
  }))
  description = "Template name => permission template. default: the template of new projects. groups: group => project permissions."
  default     = {}
  nullable    = false

  validation {
    condition     = length([for template in values(var.permission_templates) : template if template.default]) <= 1
    error_message = "One permission template at most is the default: ${join(", ", [for name, template in var.permission_templates : name if template.default])}."
  }
  validation {
    condition     = alltrue(flatten([for template in values(var.permission_templates) : [for permissions in values(template.groups) : length(setsubtract(permissions, ["admin", "codeviewer", "issueadmin", "scan", "securityhotspotadmin", "user"])) == 0]]))
    error_message = "A template grants admin, codeviewer, issueadmin, scan, securityhotspotadmin or user."
  }
}

variable "portfolios" {
  type = map(object({
    name           = string
    description    = optional(string, "")
    visibility     = optional(string, "private")
    selection_mode = optional(string, "NONE")
    regexp         = optional(string)
    tags           = optional(list(string))
    projects       = optional(set(string), [])
    applications   = optional(set(string), [])
  }))
  description = "Portfolio key => portfolio. selection_mode: NONE, MANUAL (projects), REGEXP (regexp), TAGS (tags) or REST."
  default     = {}
  nullable    = false

  validation {
    condition     = alltrue([for portfolio in values(var.portfolios) : contains(["NONE", "MANUAL", "REGEXP", "TAGS", "REST"], portfolio.selection_mode)])
    error_message = "selection_mode is NONE, MANUAL, REGEXP, TAGS or REST: ${join(", ", [for key, portfolio in var.portfolios : key if !contains(["NONE", "MANUAL", "REGEXP", "TAGS", "REST"], portfolio.selection_mode)])}."
  }
}

variable "quality_gates" {
  type = map(object({
    is_default = optional(bool, false)
    conditions = optional(map(object({
      op        = string
      threshold = string
    })), {})
  }))
  description = "Gate name => quality gate. conditions: metric key => op (GT or LT) and error threshold."
  default     = {}
  nullable    = false

  validation {
    condition     = alltrue(flatten([for gate in values(var.quality_gates) : [for condition in values(gate.conditions) : contains(["GT", "LT"], condition.op)]]))
    error_message = "The op of a condition is GT or LT."
  }
  validation {
    condition     = length([for gate in values(var.quality_gates) : gate if gate.is_default]) <= 1
    error_message = "One quality gate at most is the default: ${join(", ", [for name, gate in var.quality_gates : name if gate.is_default])}."
  }
}

variable "quality_profiles" {
  type = map(map(object({
    parent     = optional(string)
    is_default = optional(bool, false)
    editors = optional(object({
      groups = optional(set(string), [])
      users  = optional(set(string), [])
    }), {})
  })))
  description = "Language => profile name => quality profile. parent and is_default are set at creation only: a later change of parent is ignored without a warning, because the provider does not read it back. The rules of a profile are not managed."
  default     = {}
  nullable    = false

  validation {
    condition     = alltrue([for profiles in values(var.quality_profiles) : length([for profile in values(profiles) : profile if profile.is_default]) <= 1])
    error_message = "One quality profile at most is the default of a language: ${join(", ", [for language, profiles in var.quality_profiles : language if length([for profile in values(profiles) : profile if profile.is_default]) > 1])}."
  }
}

variable "secured_setting_values" {
  type        = map(string)
  description = "Secured setting key => value, for the keys of secured_settings."
  default     = {}
  sensitive   = true
  nullable    = false
}

variable "secured_settings" {
  type        = set(string)
  description = "Keys of the secured global settings."
  default     = []
  nullable    = false

  validation {
    condition     = alltrue([for key in var.secured_settings : endswith(key, ".secured")])
    error_message = "The key of a secured setting ends in .secured."
  }
}

variable "settings" {
  type = map(object({
    value        = optional(string)
    values       = optional(list(string))
    field_values = optional(list(map(string)))
  }))
  description = "Global setting key => one of value, values, field_values. A null entry is not managed, so an environment unsets a shared setting with null."
  default     = {}
  nullable    = false

  validation {
    condition     = alltrue([for setting in values(var.settings) : setting == null ? true : length([for kind in [setting.value, setting.values, setting.field_values] : kind if kind != null]) == 1])
    error_message = "A setting takes exactly one of value, values and field_values: ${join(", ", [for key, setting in var.settings : key if setting == null ? false : length([for kind in [setting.value, setting.values, setting.field_values] : kind if kind != null]) != 1])}."
  }
  validation {
    condition     = !contains(keys(var.settings), "sonar.multi-quality-mode.enabled")
    error_message = "sonar.multi-quality-mode.enabled is settable through API v2 only, which the provider does not use: set it in SonarQube."
  }
}
