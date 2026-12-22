variable "key" {
  type        = string
  description = "Portfolio key."
  nullable    = false
}

variable "portfolio" {
  type = object({
    name           = string
    description    = optional(string, "")
    visibility     = optional(string, "private")
    selection_mode = optional(string, "NONE")
    regexp         = optional(string)
    tags           = optional(list(string))
    projects       = optional(set(string), [])
    applications   = optional(set(string), [])
  })
  description = "The portfolio. selection_mode: NONE, MANUAL (projects), REGEXP (regexp), TAGS (tags) or REST. projects and applications are keys."
  nullable    = false

  validation {
    condition     = contains(["NONE", "MANUAL", "REGEXP", "TAGS", "REST"], var.portfolio.selection_mode)
    error_message = "Portfolio ${var.key}: selection_mode is NONE, MANUAL, REGEXP, TAGS or REST."
  }
}
