variable "activate" {
  type        = map(string)
  description = "Rule key => severity, for the rules that it activates or changes on top of the parent."
  default     = {}
  nullable    = false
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
