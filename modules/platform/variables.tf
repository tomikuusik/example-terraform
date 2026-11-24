# This environment's changes to var.instance and var.alm (instance.tf, alm.tf), the template name and the
# secrets. The checks of the merged values are validations here, so they run before any resource.
variable "overlay" {
  description = "This environment's changes to var.instance and var.alm: maps merge key by key (null removes the key), lists and scalars replace."
  type = object({
    instance = optional(object({
      settings         = optional(map(string), {})
      multi_settings   = optional(map(list(string)), {})
      field_settings   = optional(map(list(map(string))), {})
      secured_settings = optional(list(string))
      new_code_period  = optional(object({ type = string, value = optional(string) }))
    }), {})
    alm = optional(map(object({ managed = optional(bool, true), url = optional(string), app_id = optional(string), client_id = optional(string) })), {})
  })
  default = {}

  validation {
    condition = alltrue([for k, v in merge(var.instance.settings, var.instance.multi_settings, var.instance.field_settings,
    var.overlay.instance.settings, var.overlay.instance.multi_settings, var.overlay.instance.field_settings) : can(regex("^(sonar|provisioning)\\.", k)) if v != null])
    error_message = "Global setting keys must start with sonar. or provisioning."
  }
  validation {
    # api/settings/set (the provider) refuses it: "use the API v2".
    condition     = lookup(merge(var.instance.settings, var.overlay.instance.settings), "sonar.multi-quality-mode.enabled", null) == null
    error_message = "sonar.multi-quality-mode.enabled (MQR mode) can only be set through API v2: set it in the UI."
  }
  validation {
    condition     = alltrue([for k in var.overlay.instance.secured_settings != null ? var.overlay.instance.secured_settings : var.instance.secured_settings : endswith(k, ".secured")])
    error_message = "secured_settings lists keys ending in .secured."
  }
  validation {
    condition     = alltrue([for v in merge(var.alm, var.overlay.alm) : v == null || (v.managed ? v.url != null && v.app_id != null && v.client_id != null : v.url == null && v.app_id == null && v.client_id == null)])
    error_message = "A GitHub integration has url, app_id and client_id, or only managed = false."
  }
}

variable "permission_template_name" {
  description = "Name of the instance's default project permission template."
  type        = string
}

variable "secured_settings" {
  description = "Values for the secured settings listed in the instance data (TF_VAR_secured_settings)."
  type        = map(string)
  default     = {}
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
  sensitive = true
}

variable "after" {
  description = "What the template grants wait for, e.g. the groups an environment creates itself (a test instance's identities)."
  type        = any
  default     = null
}
