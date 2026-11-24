# ① INPUTS: the resolved data files (modules/data outputs), one variable per domain, or any value of the
# same shape. Attributes not listed here (e.g. a project's team) are dropped. The environment calls this
# module with depends_on = [module.platform]: new projects get the template's grants, bindings need
# their integration.
variable "quality" {
  description = "gates: slug => gate; profiles: \"<language>/<slug>\" => profile; profile_editors: who may edit a profile's rules."
  type = object({
    gates = map(object({
      name       = string
      is_default = optional(bool, false)
      conditions = optional(list(object({ metric = string, op = string, threshold = string })), [])
    }))
    profiles = map(object({
      name       = string
      language   = string
      parent     = optional(string)
      is_default = optional(bool, false)
    }))
    profile_editors = map(object({ profile = string, group = string, user = string }))
  })
}

variable "projects" {
  description = "Project key => fully resolved project (modules/data projects): what modules/project creates."
  type = map(object({
    key               = string
    name              = string
    visibility        = string
    quality_gate      = string
    quality_profiles  = map(string)
    tags              = list(string)
    group_permissions = map(list(string))
    user_permissions  = map(list(string))
    settings          = map(string)
    multi_settings    = map(list(string))
    field_settings    = map(list(map(string)))
    links             = map(string)
    main_branch       = string
    new_code_period   = object({ type = string, value = optional(string) })
    binding = object({
      alm                     = string
      repository              = string
      monorepo                = optional(bool, false)
      summary_comment_enabled = optional(bool)
    })
  }))

}

variable "views" {
  description = "applications / portfolios => key => view."
  type = object({
    applications = map(object({
      name        = string
      description = optional(string)
      visibility  = optional(string, "private")
      tags        = optional(list(string), [])
      projects    = list(string)
    }))
    portfolios = map(object({
      name           = string
      description    = string
      visibility     = optional(string, "private")
      selection_mode = optional(string, "MANUAL") # NONE, MANUAL, TAGS, REGEXP, REST
      regexp         = optional(string)
      tags           = optional(list(string))
      projects       = list(string)
      applications   = optional(list(string), [])
    }))
  })
}
