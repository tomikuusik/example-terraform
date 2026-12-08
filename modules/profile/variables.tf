# Defaults use nullable = false: a null from the data files means the default, as optional() did.

variable "name" {
  description = "Profile name."
  type        = string
}

variable "language" {
  description = "Language key, e.g. java."
  type        = string
}

variable "parent" {
  description = "Profile to inherit rules from, e.g. \"Sonar way\"; set at creation only."
  type        = string
  default     = null
}

variable "is_default" {
  description = "Default profile of the language; set at creation only."
  type        = bool
  default     = false
  nullable    = false
}

variable "editors" {
  description = "Groups and users that may edit the profile besides admins."
  type        = object({ groups = optional(list(string), []), users = optional(list(string), []) })
  default     = {}
  nullable    = false
}

variable "activate" {
  description = "Rule key => severity / params where not the rule's default: rules the profile activates or overrides."
  type        = map(object({ severity = optional(string), params = optional(map(string), {}) }))
  default     = {}
  nullable    = false
}

variable "deactivate" {
  description = "Parent rules the profile deactivates."
  type        = list(string)
  default     = []
  nullable    = false

  validation {
    condition     = length(setintersection(var.deactivate, keys(var.activate))) == 0
    error_message = "${var.language}/${var.name}: rules both activated and deactivated: ${join(", ", setintersection(var.deactivate, keys(var.activate)))}."
  }
}
