variable "activate" {
  type        = map(string)
  description = "Rule key => severity, for the rules that it activates or changes on top of the parent."
  default     = {}
  nullable    = false
}

variable "deactivate" {
  type        = set(string)
  description = "Keys of the rules of the parent that it switches off."
  default     = []
  nullable    = false

  validation {
    condition     = length(setintersection(keys(var.activate), var.deactivate)) == 0
    error_message = "Profile ${var.name}: a rule is in activate or in deactivate, not in both."
  }
}

variable "language" {
  type        = string
  description = "Language key, such as java."
  nullable    = false
}

variable "name" {
  type        = string
  description = "Name of the profile."
  nullable    = false
}

variable "params" {
  type        = map(map(string))
  description = "Rule key => parameter => value, for rules in activate."
  default     = {}
  nullable    = false

  validation {
    condition     = length(setsubtract(keys(var.params), keys(var.activate))) == 0
    error_message = "Profile ${var.name}: a rule in params must be in activate too."
  }
  validation {
    condition     = alltrue(flatten([for params in var.params : [for name, value in params : !can(regex("[;=]", "${name}${value}"))]]))
    error_message = "Profile ${var.name}: a parameter cannot have ; or = in it, because the provider takes them all as name=value;name=value."
  }
}

variable "parent" {
  type = object({
    name     = string
    language = optional(string)
    revision = optional(string, "")
  })
  description = "The profile that it inherits from: another instance of this module, or { name = \"...\" } for a built-in one."
  nullable    = false

  validation {
    condition     = coalesce(var.parent.language, var.language) == var.language
    error_message = "The parent of the ${var.language} profile ${var.name}, ${var.parent.name}, is for another language."
  }
}
