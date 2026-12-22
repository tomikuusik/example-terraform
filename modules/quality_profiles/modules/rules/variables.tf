variable "activate" {
  type = map(object({
    severity = optional(string)
    params   = optional(map(string), {})
  }))
  description = "Rule key => severity and params, where they differ from the parent's, or from the rule's default when the parent lacks the rule: the rules the profile activates or overrides."
  nullable    = false
}

variable "ancestors" {
  type        = string
  description = "A value that changes when the rules of a profile that this one inherits from change; empty for a profile without a managed parent."
  nullable    = false
}

variable "deactivate" {
  type        = set(string)
  description = "The rules of the parent that the profile deactivates."
  nullable    = false
}

variable "profile_key" {
  type        = string
  description = "The key that SonarQube gave the profile."
  nullable    = false
}
