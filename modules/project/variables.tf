variable "config" {
  description = "Resolved project config (modules/stack projects_resolved): gate and profile names, permissions per group and login."
  type = object({
    key               = string
    name              = string
    visibility        = optional(string, "private")
    quality_gate      = optional(string)
    quality_profiles  = optional(map(string), {})
    tags              = optional(list(string), [])
    group_permissions = optional(map(list(string)), {})
    user_permissions  = optional(map(list(string)), {})
    settings          = optional(map(string), {})
    multi_settings    = optional(map(list(string)), {})
    field_settings    = optional(map(list(map(string))), {})
    links             = optional(map(string), {})
    main_branch       = optional(string)
    new_code_period   = optional(object({ type = string, value = optional(string) }))
    binding = optional(object({
      alm                     = string
      repository              = string
      monorepo                = optional(bool, false)
      summary_comment_enabled = optional(bool)
    }))
  })
}
