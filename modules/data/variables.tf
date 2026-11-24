variable "conventions" {
  description = "Permission sets, standard groups and tags, project key pattern (module.platform output)."
  type = object({
    permission_sets     = map(list(string))
    standard_groups     = map(string)
    standard_tags       = list(string)
    project_key_pattern = string
  })
}

variable "alm" {
  description = "GitHub integration key => integration (module.platform output): the keys bindings may name."
  type        = map(object({ managed = bool }))
}

variable "data_dir" {
  description = "The data folder: quality_gates/, quality_profiles/, applications/, portfolios/, projects/."
  type        = string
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
