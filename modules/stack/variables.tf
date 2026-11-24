# ① INPUTS: the platform data (modules/platform outputs) and the resolved data files (modules/data
# outputs), one variable per domain, or any value of the same shape; and the secrets. Attributes not
# listed here (e.g. a project's team) are dropped.
variable "conventions" {
  description = "Permission sets, standard groups and tags, project key pattern."
  type = object({
    permission_sets     = map(list(string))
    standard_groups     = map(string)
    standard_tags       = list(string)
    project_key_pattern = string
  })
}

variable "instance" {
  description = "Global settings, secured setting keys (values: secured_settings), new-code period."
  type = object({
    settings         = map(string)
    multi_settings   = map(list(string))
    field_settings   = map(list(map(string)))
    secured_settings = list(string)
    new_code_period  = object({ type = string, value = optional(string) })
  })
}

variable "alm" {
  description = "GitHub integration key => { managed, url, app_id, client_id }; managed = false: key-only, not created."
  type        = map(object({ managed = bool, url = string, app_id = string, client_id = string }))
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
  description = "Project key => project after the file precedence; projects.tf adds the standard groups and tags and maps gate and profile slugs to names."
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
    condition     = alltrue([for p in var.projects : p.binding == null || contains(keys(var.alm), try(p.binding.alm, "-"))])
    error_message = "Unknown binding.alm (see modules/platform/alm.tf): ${join("; ", [for k, p in var.projects : "${k}: '${p.binding.alm}'" if p.binding != null && !contains(keys(var.alm), try(p.binding.alm, "-"))])}"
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

variable "permission_template_name" {
  description = "Name of the instance's default project permission template."
  type        = string
}

variable "secured_settings" {
  description = "Values for the secured settings listed in the instance data (TF_VAR_secured_settings)."
  type        = map(string)
  default     = {}
  sensitive   = true
}

variable "alm_secrets" {
  description = "GitHub integration key => secrets: client_secret, private_key, webhook_secret (TF_VAR_alm_secrets)."
  type = map(object({
    client_secret  = string
    private_key    = string
    webhook_secret = optional(string)
  }))
  default   = {}
  sensitive = true
}
