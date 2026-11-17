variable "conventions" {
  description = "Decoded config/conventions.yaml."
  type = object({
    permission_sets = map(list(string))
    standard_groups = map(string)
    standard_tags   = list(string)
  })
}

variable "quality_gates" {
  description = "Slug => decoded config/quality_gates/<slug>.yaml."
  type = map(object({
    name       = string
    is_default = optional(bool, false)
    conditions = optional(list(object({ metric = string, op = string, threshold = string })), [])
    editors    = optional(object({ groups = optional(list(string), []), users = optional(list(string), []) }), {})
  }))

  validation {
    condition     = length([for g in var.quality_gates : g if g.is_default]) == 1
    error_message = "Exactly one quality gate must have is_default: true."
  }
}

variable "quality_profiles" {
  description = "Language => slug => decoded config/quality_profiles/<lang>/<slug>.yaml."
  type = map(map(object({
    name       = string
    language   = string
    parent     = optional(string)
    is_default = optional(bool, false)
    editors    = optional(object({ groups = optional(list(string), []), users = optional(list(string), []) }), {})
    rules = optional(object({
      activate   = optional(map(object({ severity = optional(string), params = optional(map(string), {}) })), {})
      deactivate = optional(list(string), [])
    }), {})
  })))
}

variable "permission_template_name" {
  description = "Name of the default permission template applied to newly created projects."
  type        = string
  default     = "ACME Default"
}

variable "instance" {
  description = "Decoded config/instance.yaml."
  type = object({
    settings         = optional(map(string), {})
    secured_settings = optional(list(string), []) # keys only; values come from var.secured_settings
    new_code_period  = optional(object({ type = string, value = optional(string) }))
    plugins          = optional(list(string), [])
  })
  default = {}
}

variable "instance_settings" {
  description = "Environment-specific global sonar.* settings; win over config/instance.yaml."
  type        = map(string)
  default     = {}
}

variable "secured_settings" {
  description = "Values of the secured settings listed in config/instance.yaml (from TF_VAR_secured_settings)."
  type        = map(string)
  default     = {}
  sensitive   = true
}

variable "custom_rules" {
  description = "Custom rule key => decoded config/rules/<key>.yaml."
  type = map(object({
    name                 = string
    template_key         = string
    markdown_description = string
    severity             = optional(string)
    type                 = optional(string)
    status               = optional(string)
    params               = optional(map(string), {})
  }))
  default = {}

  validation {
    condition     = alltrue([for k in keys(var.custom_rules) : can(regex("^[a-z0-9_]+$", k))])
    error_message = "Custom rule keys (file names in config/rules/) may only contain a-z, 0-9 and _."
  }
}

variable "alm" {
  description = "DevOps platform integration key => decoded config/alm/<key>.yaml."
  type = map(object({
    type      = string
    url       = string
    app_id    = optional(string) # github only
    client_id = optional(string) # github only
  }))
  default = {}

  validation {
    condition     = alltrue([for a in values(var.alm) : contains(["github", "gitlab", "azure", "bitbucket"], a.type)])
    error_message = "alm type must be github, gitlab, azure or bitbucket."
  }
}

variable "alm_secrets" {
  description = "Integration key => secrets (from TF_VAR_alm_secrets). github: client_secret, private_key, webhook_secret; others: personal_access_token."
  type = map(object({
    client_secret         = optional(string)
    private_key           = optional(string)
    webhook_secret        = optional(string)
    personal_access_token = optional(string)
  }))
  default   = {}
  sensitive = true
}

# --- demo only: real setups get groups/users from AD/SCIM/SSO ----------------
variable "demo_groups" {
  description = "DEMO ONLY. Extra groups to create besides the standard groups (e.g. team groups)."
  type        = list(string)
  default     = []
}

variable "demo_users" {
  description = "DEMO ONLY. Non-local (SSO-style) users: login => groups, external identity, tokens."
  type = map(object({
    name              = optional(string)
    email             = optional(string)
    groups            = optional(list(string), [])
    external_identity = optional(object({ provider = string, id = string }))
    tokens = optional(map(object({
      type            = optional(string, "USER_TOKEN") # USER_TOKEN, GLOBAL_ANALYSIS_TOKEN, PROJECT_ANALYSIS_TOKEN
      project_key     = optional(string)
      expiration_date = optional(string)
    })), {})
  }))
  default = {}
}

variable "demo_service_account" {
  description = "DEMO ONLY. Login added to the service group so it gets project admin via the template. Real setups add the CI/OpenTofu service account in AD."
  type = object({
    login = string
    group = string
  })
  default = null
}
