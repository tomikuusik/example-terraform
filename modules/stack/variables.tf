variable "permission_sets" {
  description = "Permission set name => project permissions: group_roles and user_roles name a set."
  type        = map(list(string))
}

variable "standard_groups" {
  description = "Group => permission set: the lowest layer of every project's group_roles."
  type        = map(string)
}

variable "standard_tags" {
  description = "Tags every project carries."
  type        = list(string)
}

variable "project_key_pattern" {
  description = "Regex every project key matches."
  type        = string
}

variable "alm_keys" {
  description = "GitHub integration keys a project binding may name."
  type        = list(string)
}

variable "gates" {
  description = "Gate slug => gate."
  type = map(object({
    name       = string
    is_default = optional(bool, false)
    conditions = optional(list(object({ metric = string, op = string, threshold = string })), [])
  }))
}

variable "profiles" {
  description = "\"<language>/<slug>\" => quality profile."
  type = map(object({
    name       = string
    language   = string
    parent     = optional(string)
    is_default = optional(bool, false)
  }))
}

variable "profile_editors" {
  description = "\"<profile>|<group:|user:><name>\" => who may edit a profile's rules: { profile, group, user }."
  type        = map(object({ profile = string, group = string, user = string }))
}

variable "rule_activations" {
  description = "\"<profile>|<rule>\" => a rule the profile activates or overrides: { profile, rule, severity, params }."
  type        = map(object({ profile = string, rule = string, severity = optional(string), params = optional(map(string), {}) }))
}

variable "rule_deactivations" {
  description = "\"<profile>|<rule>\" => a parent rule the profile deactivates: { profile, rule }."
  type        = map(object({ profile = string, rule = string }))

  validation {
    condition     = length(setintersection(keys(var.rule_deactivations), keys(var.rule_activations))) == 0
    error_message = "Rules both activated and deactivated: ${join(", ", setintersection(keys(var.rule_deactivations), keys(var.rule_activations)))}."
  }
}

variable "projects" {
  description = "Project key => what its files set (modules/data projects): the conventions are applied in main.tf."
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
    condition     = length([for key in keys(var.projects) : key if !can(regex(var.project_key_pattern, key))]) == 0
    error_message = "Keys not matching project_key_pattern ${var.project_key_pattern}: ${join(", ", [for key in keys(var.projects) : key if !can(regex(var.project_key_pattern, key))])}."
  }
  validation {
    condition     = length(flatten([for k, p in var.projects : [for s in concat(values(p.group_roles), values(p.user_roles)) : s if !contains(keys(var.permission_sets), s)]])) == 0
    error_message = "Unknown permission sets (known: ${join(", ", keys(var.permission_sets))}): ${join("; ", flatten([for k, p in var.projects : [for s in distinct(concat(values(p.group_roles), values(p.user_roles))) : "${k}: ${s}" if !contains(keys(var.permission_sets), s)]]))}."
  }
  validation {
    condition     = length(flatten([for k, p in var.projects : [for g in p.exclude_standard_groups : g if !contains(keys(var.standard_groups), g)]])) == 0
    error_message = "exclude_standard_groups lists groups that are not standard groups: ${join("; ", flatten([for k, p in var.projects : [for g in p.exclude_standard_groups : "${k}: ${g}" if !contains(keys(var.standard_groups), g)]]))}."
  }
  validation {
    condition     = alltrue([for p in var.projects : p.binding == null || contains(var.alm_keys, try(p.binding.alm, ""))])
    error_message = "Unknown binding.alm (see alm in terraform.auto.tfvars.json): ${join("; ", [for k, p in var.projects : "${k}: ${p.binding.alm}" if p.binding != null && !contains(var.alm_keys, try(p.binding.alm, ""))])}."
  }
}

variable "applications" {
  description = "Application key => application."
  type = map(object({
    name        = string
    description = optional(string)
    visibility  = optional(string, "private")
    tags        = optional(list(string), [])
    projects    = list(string)
  }))
}

variable "portfolios" {
  description = "Portfolio key => portfolio."
  type = map(object({
    name           = string
    description    = string
    visibility     = optional(string, "private")
    selection_mode = optional(string, "MANUAL")
    regexp         = optional(string)
    tags           = optional(list(string))
    projects       = list(string)
    applications   = optional(list(string), [])
  }))
}
