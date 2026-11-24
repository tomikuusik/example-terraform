# The platform data (conventions, instance, alm: edited by the platform owners, their `default` is the
# data), then this environment's inputs: its changes (overlay), the template name, the secrets.
# The bootstrap rewrites each data variable's `default`: keep it the variable's last attribute, with literal
# values only (tools/ read it). The checks of the merged values are validations of `overlay`, so they run
# before any resource.

# Permission sets, standard groups and tags, project key pattern. Not overlaid per environment.
variable "conventions" {
  description = "Permission sets, standard groups (on every project, and the default permission template), standard tags, project key pattern."
  type = object({
    permission_sets     = map(list(string)) # name => project permissions
    standard_groups     = map(string)       # group => permission set
    standard_tags       = optional(list(string), [])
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

  default = {
    permission_sets = {}
    standard_groups = {}
  }
}

# Global settings and new-code period; environments change them with `overlay`. Secret values:
# TF_VAR_secured_settings.
variable "instance" {
  description = "Global settings, secured setting keys, new-code period."
  type = object({
    settings         = optional(map(string), {})            # e.g. { "sonar.dbcleaner.daysBeforeDeletingClosedIssues" = "30" }
    multi_settings   = optional(map(list(string)), {})      # e.g. { "sonar.global.exclusions" = ["**/generated/**"] }
    field_settings   = optional(map(list(map(string))), {}) # e.g. sonar.issue.ignore.multicriteria
    secured_settings = optional(list(string), [])           # keys only
    new_code_period  = optional(object({ type = string, value = optional(string) }))
  })

  default = {}
}

# GitHub integrations: key => { url, app_id, client_id }; key => { managed = false }: an integration
# OpenTofu leaves alone, bindings may still name it. Environments change it with `overlay`. Secrets:
# TF_VAR_alm_secrets.
variable "alm" {
  description = "GitHub integration key => { managed, url, app_id, client_id }."
  type        = map(object({ managed = optional(bool, true), url = optional(string), app_id = optional(string), client_id = optional(string) }))

  default = {}
}

# This environment's changes to var.instance and var.alm.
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
