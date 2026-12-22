variable "applications" {
  type        = set(string)
  description = "The keys of its applications."
  default     = []
  nullable    = false
}

variable "description" {
  type        = string
  description = "What the portfolio is."
  default     = ""
  nullable    = false
}

variable "key" {
  type        = string
  description = "Portfolio key."
  nullable    = false
}

variable "name" {
  type        = string
  description = "Display name."
  nullable    = false
}

variable "projects" {
  type        = set(string)
  description = "The keys of its projects, for selection_mode MANUAL."
  default     = []
  nullable    = false
}

variable "regexp" {
  type        = string
  description = "The expression that selects projects, for selection_mode REGEXP."
  default     = null
}

variable "selection_mode" {
  type        = string
  description = "How the portfolio selects projects: NONE, MANUAL (projects), REGEXP (regexp), TAGS (tags) or REST."
  default     = "NONE"
  nullable    = false

  validation {
    condition     = contains(["NONE", "MANUAL", "REGEXP", "TAGS", "REST"], var.selection_mode)
    error_message = "Portfolio ${var.key}: selection_mode is NONE, MANUAL, REGEXP, TAGS or REST."
  }
}

variable "tags" {
  type        = list(string)
  description = "The tags that select projects, for selection_mode TAGS."
  default     = null
}

variable "visibility" {
  type        = string
  description = "private or public."
  default     = "private"
  nullable    = false
}
