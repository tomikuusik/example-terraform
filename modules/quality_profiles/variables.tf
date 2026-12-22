variable "quality_profiles" {
  type = map(map(object({
    parent          = optional(string)
    built_in_parent = optional(string)
    is_default      = optional(bool, false)
    editors = optional(object({
      groups = optional(set(string), [])
      users  = optional(set(string), [])
    }), {})
    activate = optional(map(object({
      severity = optional(string)
      params   = optional(map(string), {})
    })), {})
    deactivate = optional(set(string), [])
  })))
  description = "Language => profile name => quality profile. parent: one of these profiles; built_in_parent: one that is built in. Both and is_default are set at creation only: a later change of parent is ignored without a warning, because the provider does not read it back. activate: rule key => severity and params, where they differ from the parent's, or from the rule's default when the parent lacks the rule. deactivate: rules of the parent."
  default     = {}
  nullable    = false

  validation {
    condition     = alltrue([for profiles in values(var.quality_profiles) : length([for profile in values(profiles) : profile if profile.is_default]) <= 1])
    error_message = "One quality profile at most is the default of a language: ${join(", ", [for language, profiles in var.quality_profiles : language if length([for profile in values(profiles) : profile if profile.is_default]) > 1])}."
  }
  validation {
    condition     = alltrue(flatten([for profiles in values(var.quality_profiles) : [for profile in values(profiles) : [for activation in values(profile.activate) : [for name, value in activation.params : length(regexall("[;=]", "${name}${value}")) == 0]]]]))
    error_message = "A rule parameter name or value has ; or = in it, and the provider sends parameters as name=value;name=value."
  }
  validation {
    condition     = alltrue(flatten([for profiles in values(var.quality_profiles) : [for profile in values(profiles) : length(setintersection(keys(profile.activate), profile.deactivate)) == 0]]))
    error_message = "A rule is in activate or in deactivate of a profile, not in both."
  }
  validation {
    condition     = alltrue(flatten([for profiles in values(var.quality_profiles) : [for profile in values(profiles) : profile.parent == null || profile.built_in_parent == null]]))
    error_message = "A quality profile has parent or built_in_parent, not both."
  }
}
