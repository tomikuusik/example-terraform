# The platform data (modules/defaults outputs, or any value of the same shape), checked here before any
# resource uses it, then the template name, the secrets and what the template grants wait for.
variable "conventions" {
  description = "Permission sets, standard groups (on every project, and the default permission template), standard tags, project key pattern."
  type = object({
    permission_sets     = map(list(string))
    standard_groups     = map(string)
    standard_tags       = list(string)
    project_key_pattern = string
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

variable "instance" {
  description = "Global settings, secured setting keys (values: secured_settings), new-code period."
  type = object({
    settings         = map(string)
    multi_settings   = map(list(string))
    field_settings   = map(list(map(string)))
    secured_settings = list(string)
    new_code_period  = object({ type = string, value = optional(string) })
  })

  validation {
    condition     = alltrue([for k in concat(keys(var.instance.settings), keys(var.instance.multi_settings), keys(var.instance.field_settings)) : can(regex("^(sonar|provisioning)\\.", k))])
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

variable "alm" {
  description = "GitHub integration key => { managed, url, app_id, client_id }; managed = false: key-only, not created."
  type        = map(object({ managed = bool, url = string, app_id = string, client_id = string }))

  validation {
    condition     = alltrue([for v in var.alm : v.managed ? v.url != null && v.app_id != null && v.client_id != null : v.url == null && v.app_id == null && v.client_id == null])
    error_message = "A GitHub integration needs url, app_id and client_id (this instance's: set them in the environment's overlay), or managed = false."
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
