variable "conventions" {
  description = "Only the part of config/conventions.yaml this module needs."
  type = object({
    permission_sets     = map(list(string))
    standard_groups     = map(string)
    project_key_pattern = optional(string, "^\\S+$")
  })
}

variable "config" {
  description = "Fully resolved project config (precedence already applied by the factory). Gate/profile values are SonarQube names, not slugs."
  type = object({
    key                     = string
    name                    = string
    visibility              = optional(string, "private")
    quality_gate            = optional(string)
    quality_profiles        = optional(map(string), {}) # language => profile name
    tags                    = optional(list(string), [])
    group_roles             = optional(map(string), {}) # group => permission set
    user_roles              = optional(map(string), {}) # login => permission set
    exclude_standard_groups = optional(list(string), [])
    settings                = optional(map(string), {}) # sonar.* => value
    links                   = optional(map(string), {}) # link name => URL
    main_branch             = optional(string)
    new_code_period         = optional(object({ type = string, value = optional(string) }))
    binding = optional(object({
      alm                     = string # key in config/alm/
      repository              = string # org/repo
      monorepo                = optional(bool, false)
      summary_comment_enabled = optional(bool)
    }))
  })

  validation {
    condition     = can(regex(var.conventions.project_key_pattern, var.config.key))
    error_message = "Project key '${var.config.key}' does not match project_key_pattern ${var.conventions.project_key_pattern} (config/conventions.yaml)."
  }
  validation {
    condition     = contains(["public", "private"], var.config.visibility)
    error_message = "visibility must be 'public' or 'private'."
  }
  validation {
    condition     = contains(["SPECIFIC_ANALYSIS", "PREVIOUS_VERSION", "NUMBER_OF_DAYS", "REFERENCE_BRANCH"], try(var.config.new_code_period.type, "PREVIOUS_VERSION"))
    error_message = "new_code_period.type must be SPECIFIC_ANALYSIS, PREVIOUS_VERSION, NUMBER_OF_DAYS or REFERENCE_BRANCH."
  }
  validation {
    condition     = alltrue([for k in keys(var.config.settings) : startswith(k, "sonar.")])
    error_message = "settings keys must start with 'sonar.'."
  }
}
