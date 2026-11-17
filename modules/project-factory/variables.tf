variable "data_path" {
  description = "Folder with one sub-folder per team/area: <team>/_team.yml and <team>/<KEY>.yaml."
  type        = string
}

variable "conventions" {
  description = "Decoded config/conventions.yaml."
  type = object({
    permission_sets = map(list(string))
    standard_groups = map(string)
    standard_tags   = list(string)
  })
}

# Same shape for defaults and overrides; unset attributes are ignored.
variable "data_defaults" {
  description = "Lowest precedence: used when neither _team.yml nor the project file sets a value."
  type = object({
    visibility       = optional(string)
    quality_gate     = optional(string)
    quality_profiles = optional(map(string))
    tags             = optional(list(string))
    group_roles      = optional(map(string))
    user_roles       = optional(map(string))
    settings         = optional(map(string))
    links            = optional(map(string))
    main_branch      = optional(string)
    new_code_period  = optional(object({ type = string, value = optional(string) }))
  })
  default = {}
}

variable "data_overrides" {
  description = "Highest precedence: wins over _team.yml and the project file."
  type = object({
    visibility       = optional(string)
    quality_gate     = optional(string)
    quality_profiles = optional(map(string))
    tags             = optional(list(string))
    group_roles      = optional(map(string))
    user_roles       = optional(map(string))
    settings         = optional(map(string))
    links            = optional(map(string))
    main_branch      = optional(string)
    new_code_period  = optional(object({ type = string, value = optional(string) }))
  })
  default = {}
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

variable "alm_types" {
  description = "DevOps platform integration key => type, from module.platform.alm_types."
  type        = map(string)
  default     = {}
}

variable "bindings_enabled" {
  description = "Whether the edition supports repository bindings (Developer+). If false, bindings in project files are skipped (output skipped_bindings)."
  type        = bool
  default     = false
}
