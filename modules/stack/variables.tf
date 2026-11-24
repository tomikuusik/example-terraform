# ① INPUTS: the platform conventions (modules/defaults outputs) and the data files (modules/data outputs),
# one variable per domain, or any value of the same shape. Attributes not listed here (e.g. a project's
# team) are dropped. The environment calls this module with depends_on = [module.platform]: new projects
# get the template's grants, bindings need their integration.
variable "conventions" {
  description = "Permission sets, standard groups and tags, project key pattern: applied to every project (projects.tf)."
  type = object({
    permission_sets     = map(list(string))
    standard_groups     = map(string)
    standard_tags       = list(string)
    project_key_pattern = string
  })
}

variable "alm" {
  description = "GitHub integration key => { managed }: the keys a project binding may name."
  type        = map(object({ managed = bool }))
}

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
  description = "Project key => what its files set (modules/data projects): the conventions are applied in projects.tf."
  type = map(object({
    key                     = string
    name                    = string
    visibility              = string
    quality_gate            = string
    quality_profiles        = map(string)
    tags                    = list(string)
    group_roles             = map(string)
    user_roles              = map(string)
    exclude_standard_groups = list(string)
    settings                = map(string)
    multi_settings          = map(list(string))
    field_settings          = map(list(map(string)))
    links                   = map(string)
    main_branch             = string
    new_code_period         = object({ type = string, value = optional(string) })
    binding = object({
      alm                     = string
      repository              = string
      monorepo                = optional(bool, false)
      summary_comment_enabled = optional(bool)
    })
  }))

  validation {
    condition     = length([for k, p in var.projects : k if !can(regex(var.conventions.project_key_pattern, k))]) == 0
    error_message = "Keys not matching project_key_pattern ${var.conventions.project_key_pattern}: ${join(", ", [for k, p in var.projects : k if !can(regex(var.conventions.project_key_pattern, k))])}."
  }
  validation {
    condition     = length(flatten([for k, p in var.projects : [for s in concat(values(p.group_roles), values(p.user_roles)) : s if !contains(keys(var.conventions.permission_sets), s)]])) == 0
    error_message = "Unknown permission sets (known: ${join(", ", keys(var.conventions.permission_sets))}): ${join("; ", flatten([for k, p in var.projects : [for s in distinct(concat(values(p.group_roles), values(p.user_roles))) : "${k}: ${s}" if !contains(keys(var.conventions.permission_sets), s)]]))}."
  }
  validation {
    condition     = length(flatten([for k, p in var.projects : [for g in p.exclude_standard_groups : g if !contains(keys(var.conventions.standard_groups), g)]])) == 0
    error_message = "exclude_standard_groups lists groups that are not standard groups: ${join("; ", flatten([for k, p in var.projects : [for g in p.exclude_standard_groups : "${k}: ${g}" if !contains(keys(var.conventions.standard_groups), g)]]))}."
  }
  validation {
    condition     = alltrue([for p in var.projects : p.binding == null || contains(keys(var.alm), try(p.binding.alm, ""))])
    error_message = "Unknown binding.alm (see modules/defaults/variables.tf, alm): ${join("; ", [for k, p in var.projects : "${k}: ${p.binding.alm}" if p.binding != null && !contains(keys(var.alm), try(p.binding.alm, ""))])}."
  }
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
