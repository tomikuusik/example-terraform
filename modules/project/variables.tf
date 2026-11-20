variable "conventions" {
  description = "Only the part of platform/conventions.tf this module needs."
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
    settings                = optional(map(string), {})            # sonar.* => value
    multi_settings          = optional(map(list(string)), {})      # sonar.* => values, e.g. sonar.exclusions
    field_settings          = optional(map(list(map(string))), {}) # sonar.* => field sets, e.g. sonar.issue.ignore.multicriteria
    links                   = optional(map(string), {})            # link name => URL
    main_branch             = optional(string)
    new_code_period         = optional(object({ type = string, value = optional(string) }))
    binding = optional(object({
      alm                     = string # key in platform/alm.tf
      repository              = string # org/repo
      monorepo                = optional(bool, false)
      summary_comment_enabled = optional(bool)
    }))
  })

  validation {
    condition     = can(regex(var.conventions.project_key_pattern, var.config.key))
    error_message = "Project key '${var.config.key}' does not match project_key_pattern ${var.conventions.project_key_pattern} (platform/conventions.tf)."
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
    condition     = alltrue([for k in concat(keys(var.config.settings), keys(var.config.multi_settings), keys(var.config.field_settings)) : startswith(k, "sonar.")])
    error_message = "settings keys must start with 'sonar.'."
  }
  validation {
    condition     = length(concat(keys(var.config.settings), keys(var.config.multi_settings), keys(var.config.field_settings))) == length(distinct(concat(keys(var.config.settings), keys(var.config.multi_settings), keys(var.config.field_settings))))
    error_message = "A setting key may be in only one of settings, multi_settings, field_settings."
  }
}
