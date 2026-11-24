variable "conventions" {
  description = "Only the part of modules/platform/variables.tf (conventions) this module needs."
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
      alm                     = string # key in modules/platform/variables.tf (alm)
      repository              = string # org/repo
      monorepo                = optional(bool, false)
      summary_comment_enabled = optional(bool)
    }))
  })

  validation {
    condition     = can(regex(var.conventions.project_key_pattern, var.config.key))
    error_message = "Project key '${var.config.key}' does not match project_key_pattern ${var.conventions.project_key_pattern} (modules/platform/variables.tf (conventions))."
  }
  # A validation, not a precondition on the grant: an unknown set grants nothing, so its grant is filtered out.
  validation {
    condition     = alltrue([for s in concat(values(var.config.group_roles), values(var.config.user_roles)) : contains(keys(var.conventions.permission_sets), s)])
    error_message = "Project ${var.config.key}: group_roles / user_roles use unknown permission sets ${jsonencode(setsubtract(concat(values(var.config.group_roles), values(var.config.user_roles)), keys(var.conventions.permission_sets)))}. Known: ${join(", ", keys(var.conventions.permission_sets))}."
  }
  validation {
    condition     = alltrue([for g in var.config.exclude_standard_groups : contains(keys(var.conventions.standard_groups), g)])
    error_message = "Project ${var.config.key}: exclude_standard_groups may only list standard groups (${join(", ", keys(var.conventions.standard_groups))})."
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
