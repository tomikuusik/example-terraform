variable "data_paths" {
  description = "Project folders, each with one sub-folder per team/area: <team>/_team.yml and <team>/<KEY>.yaml. A key in two of them fails the plan."
  type        = list(string)
}

variable "exclude_projects" {
  description = "Project keys not managed here (output unknown_selectors lists keys no file has)."
  type        = list(string)
  default     = []
}

variable "project_overrides" {
  description = "Project key => fields that win over the project file: a last precedence layer."
  type        = any
  default     = {}
}

variable "conventions" {
  description = "platform/conventions.tf."
  type = object({
    permission_sets     = map(list(string))
    standard_groups     = map(string)
    standard_tags       = list(string)
    project_key_pattern = optional(string, "^\\S+$") # regexp every project key must match
  })
}

variable "data_merges" {
  description = "Always added to every project: tags are appended, group_roles are a base the project may adjust (or drop via exclude_standard_groups)."
  type = object({
    tags        = optional(list(string), [])
    group_roles = optional(map(string), {})
  })
  default = {}
}

variable "quality_gate_names" {
  description = "Gate slug (file name) => SonarQube gate name. Built-in gates may be added by name, e.g. { sonar-way = \"Sonar way\" }."
  type        = map(string)
}

variable "quality_profile_names" {
  description = "Language => profile slug => SonarQube profile name."
  type        = map(map(string))
}

variable "alm_keys" {
  description = "Keys of the GitHub integrations bindings may name, from module.platform.alm_keys."
  type        = list(string)
  default     = []
}

variable "bindings_enabled" {
  description = "Whether the edition supports repository bindings (Developer+). If false, bindings in project files are skipped (output skipped_bindings)."
  type        = bool
  default     = false
}
