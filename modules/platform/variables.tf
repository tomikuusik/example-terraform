variable "permission_sets" {
  description = "Permission set name => project permissions."
  type        = map(list(string))
  nullable    = false

  validation {
    condition     = alltrue([for p in flatten(values(var.permission_sets)) : contains(["admin", "codeviewer", "issueadmin", "scan", "securityhotspotadmin", "user"], p)])
    error_message = "permission_sets may only use admin, codeviewer, issueadmin, scan, securityhotspotadmin, user."
  }
}

variable "standard_groups" {
  description = "Group => permission set: on every project, and the default permission template."
  type        = map(string)
  nullable    = false

  validation {
    condition     = alltrue([for set in values(var.standard_groups) : contains(keys(var.permission_sets), set)])
    error_message = "standard_groups must name permission sets from permission_sets."
  }
}

variable "settings" {
  description = "Global settings, key => value."
  type        = map(string)
  default     = {}
  nullable    = false

  validation {
    condition     = alltrue([for k in keys(var.settings) : can(regex("^(sonar|provisioning)\\.", k))])
    error_message = "Global setting keys must start with sonar. or provisioning."
  }
  validation {
    condition     = !contains(keys(var.settings), "sonar.multi-quality-mode.enabled")
    error_message = "sonar.multi-quality-mode.enabled (MQR mode) can only be set through API v2: set it in the UI."
  }
  validation {
    condition     = length(var.settings) + length(var.multi_settings) + length(var.field_settings) == length(setunion(keys(var.settings), keys(var.multi_settings), keys(var.field_settings)))
    error_message = "A setting key may be in only one of settings, multi_settings and field_settings."
  }
}

variable "multi_settings" {
  description = "Multi-value global settings, key => values."
  type        = map(list(string))
  default     = {}
  nullable    = false

  validation {
    condition     = alltrue([for k in keys(var.multi_settings) : can(regex("^(sonar|provisioning)\\.", k))])
    error_message = "Global setting keys must start with sonar. or provisioning."
  }
}

variable "field_settings" {
  description = "Field-set global settings, key => list of { field = value }."
  type        = map(list(map(string)))
  default     = {}
  nullable    = false

  validation {
    condition     = alltrue([for k in keys(var.field_settings) : can(regex("^(sonar|provisioning)\\.", k))])
    error_message = "Global setting keys must start with sonar. or provisioning."
  }
}

variable "secured_setting_keys" {
  description = "Keys of the secured global settings (values: secured_settings)."
  type        = list(string)
  default     = []
  nullable    = false

  validation {
    condition     = alltrue([for k in var.secured_setting_keys : endswith(k, ".secured")])
    error_message = "secured_setting_keys lists keys ending in .secured."
  }
}

variable "new_code_period" {
  description = "The instance's new-code period; null: not managed."
  type        = object({ type = string, value = optional(string) })
  default     = null
}

variable "alm" {
  description = "GitHub integration key => { managed, url, app_id, client_id }; managed = false: key-only, not created."
  type        = map(object({ managed = optional(bool, true), url = optional(string), app_id = optional(string), client_id = optional(string) }))
  default     = {}
  nullable    = false

  validation {
    condition     = alltrue([for v in var.alm : v.managed ? v.url != null && v.app_id != null && v.client_id != null : v.url == null && v.app_id == null && v.client_id == null])
    error_message = "A GitHub integration needs url, app_id and client_id, or managed = false."
  }
}

variable "permission_template_name" {
  description = "Name of the instance's default project permission template."
  type        = string
  nullable    = false
}

variable "secured_settings" {
  description = "Values for the keys in secured_setting_keys (TF_VAR_secured_settings)."
  type        = map(string)
  default     = {}
  nullable    = false
  sensitive   = true
}

variable "alm_secrets" {
  description = "GitHub integration key => secrets: client_secret, private_key, webhook_secret (TF_VAR_alm_secrets)."
  type = map(object({
    client_secret  = string
    private_key    = string
    webhook_secret = optional(string)
  }))
  default   = {}
  nullable  = false
  sensitive = true
}

variable "after" {
  description = "What the template grants wait for, e.g. the groups an environment creates itself (a test instance's identities)."
  type        = any
  default     = null
}

variable "standard_tags" {
  description = "Tags every project carries."
  type        = list(string)
  default     = []
  nullable    = false
}

variable "project_key_pattern" {
  description = "Regex every project key matches."
  type        = string
  default     = "^[A-Za-z0-9_.:-]+$"
  nullable    = false

  validation {
    condition     = can(regexall(var.project_key_pattern, ""))
    error_message = "project_key_pattern ${var.project_key_pattern} is not a valid regular expression."
  }
}
