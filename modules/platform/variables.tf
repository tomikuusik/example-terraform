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
  })))
}

variable "permission_template_name" {
  description = "Name of the default permission template applied to newly created projects."
  type        = string
  default     = "ACME Default"
}

variable "instance_settings" {
  description = "Global (instance-level) sonar.* settings."
  type        = map(string)
  default     = {}
}

# --- demo only: real setups get groups/users from AD/SCIM/SSO ----------------
variable "demo_groups" {
  description = "DEMO ONLY. Extra groups to create besides the standard groups (e.g. team groups)."
  type        = list(string)
  default     = []
}

variable "demo_users" {
  description = "DEMO ONLY. Non-local (SSO-style) users to create, e.g. CI service users."
  type        = list(string)
  default     = []
}

variable "demo_service_account" {
  description = "DEMO ONLY. Login added to the service group so it gets project admin via the template. Real setups add the CI/OpenTofu service account in AD."
  type = object({
    login = string
    group = string
  })
  default = null
}
