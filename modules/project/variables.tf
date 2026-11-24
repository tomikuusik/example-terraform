variable "config" {
  description = "Fully resolved project config (modules/stack projects_resolved): permissions, gate and profile names. Checked in modules/data and modules/stack."
  type = object({
    key               = string
    name              = string
    visibility        = optional(string, "private")
    quality_gate      = optional(string)
    quality_profiles  = optional(map(string), {}) # language => profile name
    tags              = optional(list(string), [])
    group_permissions = optional(map(list(string)), {})      # group => permissions, none empty
    user_permissions  = optional(map(list(string)), {})      # login => permissions, none empty
    settings          = optional(map(string), {})            # sonar.* => value
    multi_settings    = optional(map(list(string)), {})      # sonar.* => values, e.g. sonar.exclusions
    field_settings    = optional(map(list(map(string))), {}) # sonar.* => field sets, e.g. sonar.issue.ignore.multicriteria
    links             = optional(map(string), {})            # link name => URL
    main_branch       = optional(string)
    new_code_period   = optional(object({ type = string, value = optional(string) }))
    binding = optional(object({
      alm                     = string # key in modules/defaults/variables.tf (alm)
      repository              = string # org/repo
      monorepo                = optional(bool, false)
      summary_comment_enabled = optional(bool)
    }))
  })
}
