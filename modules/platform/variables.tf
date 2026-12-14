variable "after" {
  type        = any
  description = "What the template grants wait for, e.g. the groups an environment creates itself (a test instance's identities)."
  default     = null
}

variable "alm" {
  type        = map(object({ managed = optional(bool, true), url = optional(string), app_id = optional(string), client_id = optional(string) }))
  description = "GitHub integration key => { managed, url, app_id, client_id }; managed = false: key-only, not created."
  default     = {}
  nullable    = false

  validation {
    condition     = alltrue([for v in var.alm : v.managed ? v.url != null && v.app_id != null && v.client_id != null : v.url == null && v.app_id == null && v.client_id == null])
    error_message = "A GitHub integration needs url, app_id and client_id, or managed = false."
  }
}

variable "alm_secrets" {
  type = map(object({
    client_secret  = string
    private_key    = string
    webhook_secret = optional(string)
  }))
  description = "GitHub integration key => secrets: client_secret, private_key, webhook_secret (TF_VAR_alm_secrets)."
  default     = {}
  sensitive   = true
  nullable    = false
}

variable "field_settings" {
  type        = map(list(map(string)))
  description = "Field-set global settings, key => list of { field = value }."
  default     = {}
  nullable    = false

  validation {
    condition     = alltrue([for k in keys(var.field_settings) : can(regex("^(sonar|provisioning)\\.", k))])
    error_message = "Global setting keys must start with sonar. or provisioning."
  }
}

variable "multi_settings" {
  type        = map(list(string))
  description = "Multi-value global settings, key => values."
  default     = {}
  nullable    = false

  validation {
    condition     = alltrue([for k in keys(var.multi_settings) : can(regex("^(sonar|provisioning)\\.", k))])
    error_message = "Global setting keys must start with sonar. or provisioning."
  }
}

variable "new_code_period" {
  type        = object({ type = string, value = optional(string) })
  description = "The instance's new-code period; null: not managed."
  default     = null
}

variable "permission_sets" {
  type        = map(list(string))
  description = "Permission set name => project permissions."
  nullable    = false

  validation {
    condition     = alltrue([for p in flatten(values(var.permission_sets)) : contains(["admin", "codeviewer", "issueadmin", "scan", "securityhotspotadmin", "user"], p)])
    error_message = "permission_sets may only use admin, codeviewer, issueadmin, scan, securityhotspotadmin, user."
  }
}

variable "permission_template_name" {
  type        = string
  description = "Name of the instance's default project permission template."
  nullable    = false
}

variable "project_key_pattern" {
  type        = string
  description = "Regex every project key matches."
  default     = "^[A-Za-z0-9_.:-]+$"
  nullable    = false

  validation {
    condition     = can(regexall(var.project_key_pattern, ""))
    error_message = "project_key_pattern ${var.project_key_pattern} is not a valid regular expression."
  }
}

variable "secured_setting_keys" {
  type        = list(string)
  description = "Keys of the secured global settings (values: secured_settings)."
  default     = []
  nullable    = false

  validation {
    condition     = alltrue([for k in var.secured_setting_keys : endswith(k, ".secured")])
    error_message = "secured_setting_keys lists keys ending in .secured."
  }
}

variable "secured_settings" {
  type        = map(string)
  description = "Values for the keys in secured_setting_keys (TF_VAR_secured_settings)."
  default     = {}
  sensitive   = true
  nullable    = false
}

variable "settings" {
  type        = map(string)
  description = "Global settings, key => value."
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

variable "standard_groups" {
  type        = map(string)
  description = "Group => permission set: on every project, and the default permission template."
  nullable    = false

  validation {
    condition     = alltrue([for set in values(var.standard_groups) : contains(keys(var.permission_sets), set)])
    error_message = "standard_groups must name permission sets from permission_sets."
  }
}

variable "standard_tags" {
  type        = list(string)
  description = "Tags every project carries."
  default     = []
  nullable    = false
}
