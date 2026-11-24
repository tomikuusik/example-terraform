# ① INPUTS: where the data is, the platform data (platform/), this environment's options and secrets.
variable "data_dir" {
  description = "Folder with config/ (gates, profiles, views) and projects/."
  type        = string
}

variable "platform" {
  description = "The platform data module (platform/): conventions, instance, alm."
  type = object({
    conventions = object({
      permission_sets     = map(list(string))
      standard_groups     = map(string)
      standard_tags       = list(string)
      project_key_pattern = optional(string, "^\\S+$") # regexp every project key must match
    })
    instance = object({
      settings         = optional(map(string), {})
      multi_settings   = optional(map(list(string)), {})      # e.g. sonar.global.exclusions
      field_settings   = optional(map(list(map(string))), {}) # field sets
      secured_settings = optional(list(string), [])           # keys only; values come from var.secured_settings
      new_code_period  = optional(object({ type = string, value = optional(string) }))
    })
    alm = map(object({
      managed   = optional(bool, true)
      url       = optional(string)
      app_id    = optional(string)
      client_id = optional(string)
    }))
  })

  validation {
    # SonarQube 26.11 also lists architectureadmin, but its permissions API never grants it.
    condition     = alltrue([for p in flatten(values(var.platform.conventions.permission_sets)) : contains(["admin", "codeviewer", "issueadmin", "scan", "securityhotspotadmin", "user"], p)])
    error_message = "permission_sets may only use admin, codeviewer, issueadmin, scan, securityhotspotadmin, user."
  }
  validation {
    condition     = alltrue([for set in values(var.platform.conventions.standard_groups) : contains(keys(var.platform.conventions.permission_sets), set)])
    error_message = "standard_groups must name permission sets from permission_sets."
  }
  validation {
    condition     = alltrue([for v in var.platform.alm : v.managed ? v.url != null && v.app_id != null && v.client_id != null : v.url == null && v.app_id == null && v.client_id == null])
    error_message = "A GitHub integration has url, app_id and client_id, or only managed = false."
  }
}

variable "overlay" {
  description = "This environment's changes to the platform data: maps merge key by key (null removes the key), lists and scalars replace."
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
    condition     = alltrue([for v in var.overlay.alm : v == null ? true : (v.managed ? v.url != null && v.app_id != null && v.client_id != null : v.url == null && v.app_id == null && v.client_id == null)])
    error_message = "A GitHub integration has url, app_id and client_id, or only managed = false."
  }
}

variable "extra_projects_dirs" {
  description = "More project folders (same layout as projects/), e.g. environments/<env>/projects for projects only this environment has."
  type        = list(string)
  default     = []
}

variable "exclude_projects" {
  description = "Project keys this environment does not manage. An unknown key fails the plan."
  type        = list(string)
  default     = []
}

variable "project_overrides" {
  description = "Project key => fields that win over the project file (a last precedence layer). An unknown key fails the plan."
  type        = any
  default     = {}

  validation {
    # type any skips the schemas: refuse what a project file cannot have.
    condition     = alltrue([for o in values(var.project_overrides) : alltrue([for f in keys(o) : contains(local.override_fields, f)])])
    error_message = "project_overrides: unknown fields ${jsonencode(setsubtract(flatten([for o in values(var.project_overrides) : keys(o)]), local.override_fields))}. Allowed: ${join(", ", local.override_fields)}."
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
