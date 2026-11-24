variable "data_dir" {
  description = "Folder with config/ (gates, profiles, views) and projects/."
  type        = string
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
