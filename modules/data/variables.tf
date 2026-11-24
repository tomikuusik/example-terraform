variable "data_dir" {
  description = "The data folder: quality_gates/, quality_profiles/, applications/, portfolios/, projects/."
  type        = string
}

variable "extra_projects_dirs" {
  description = "More project trees, laid out like projects/ and joining its folder paths, e.g. environments/<env>/projects for projects only this environment has."
  type        = list(string)
  default     = []
}

variable "folders" {
  description = <<-EOT
    Folders defined in HCL instead of files, joining the same folder tree: path, and optionally defaults,
    application and portfolio (the fields of _defaults.yml, _application.yml, _portfolio.yml) and
    projects (key => the fields of a project file).
  EOT
  type        = any
  default     = []

  validation {
    condition     = alltrue([for folder in var.folders : can(regex(local.folder_path_pattern, folder.path))])
    error_message = "folders: every path is relative, like \"payments/checkout\" (no leading or trailing /, no segment starting with a dot)."
  }
  validation {
    condition     = alltrue([for folder in var.folders : alltrue([for attribute in keys(folder) : contains(local.folder_attributes, attribute)])])
    error_message = "folders: a folder has only ${join(", ", local.folder_attributes)}."
  }
}

variable "exclude_projects" {
  description = "Project keys this environment does not manage. An unknown key fails the plan."
  type        = list(string)
  default     = []
}

variable "project_overrides" {
  description = "Project key => fields that win over the project file (the last precedence layer). An unknown key fails the plan."
  type        = any
  default     = {}

  validation {
    condition     = alltrue([for override in values(var.project_overrides) : alltrue([for field in keys(override) : contains(local.project_fields, field)])])
    error_message = "project_overrides: unknown fields ${jsonencode(setsubtract(flatten([for override in values(var.project_overrides) : keys(override)]), local.project_fields))}. Allowed: ${join(", ", local.project_fields)}."
  }
}
