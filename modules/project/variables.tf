variable "conventions" {
  description = "Only the part of config/conventions.yaml this module needs."
  type = object({
    permission_sets = map(list(string))
    standard_groups = map(string)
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
    settings                = optional(map(string), {}) # sonar.* => value
  })

  validation {
    condition     = can(regex("^[A-Z][A-Z0-9]*:[a-z0-9][a-z0-9._-]*$", var.config.key))
    error_message = "Project key must look like 'PAY:checkout' (upper-case prefix, colon, lower-case name)."
  }
  validation {
    condition     = contains(["public", "private"], var.config.visibility)
    error_message = "visibility must be 'public' or 'private'."
  }
  validation {
    condition     = alltrue([for k in keys(var.config.settings) : startswith(k, "sonar.")])
    error_message = "settings keys must start with 'sonar.'."
  }
}
