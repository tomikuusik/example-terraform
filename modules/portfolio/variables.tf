variable "applications" {
  type        = set(string)
  description = "Keys of its applications: module.<application>.key."
  default     = []
  nullable    = false
}

variable "description" {
  type        = string
  description = "Description."
  default     = ""
  nullable    = false
}

variable "key" {
  type        = string
  description = "Portfolio key."
  nullable    = false

  validation {
    condition     = trimspace(var.key) != ""
    error_message = "key must not be empty."
  }
}

variable "name" {
  type        = string
  description = "Portfolio name."
  nullable    = false

  validation {
    condition     = trimspace(var.name) != ""
    error_message = "name must not be empty."
  }
}

variable "projects" {
  type        = set(string)
  description = "Keys of its projects for selection_mode MANUAL: module.<project>.key."
  default     = []
  nullable    = false
}

variable "regexp" {
  type        = string
  description = "Project key regex for selection_mode REGEXP."
  default     = null
}

variable "selection_mode" {
  type        = string
  description = "NONE (no projects of its own: applications only), MANUAL, REGEXP, TAGS or REST."
  default     = "NONE"
  nullable    = false

  validation {
    condition     = contains(["NONE", "MANUAL", "REGEXP", "TAGS", "REST"], var.selection_mode)
    error_message = "selection_mode must be NONE, MANUAL, REGEXP, TAGS or REST."
  }
  validation {
    condition     = var.selection_mode != "MANUAL" || length(var.projects) > 0
    error_message = "selection_mode MANUAL needs at least one project."
  }
  validation {
    condition     = var.selection_mode != "REGEXP" || (var.regexp == null ? false : trimspace(var.regexp) != "")
    error_message = "selection_mode REGEXP needs a regexp."
  }
  validation {
    condition     = var.selection_mode != "TAGS" || length(coalesce(var.tags, [])) > 0
    error_message = "selection_mode TAGS needs at least one tag."
  }
}

variable "tags" {
  type        = list(string)
  description = "Project tags for selection_mode TAGS."
  default     = null
}

variable "visibility" {
  type        = string
  description = "private or public."
  default     = "private"
  nullable    = false

  validation {
    condition     = contains(["private", "public"], var.visibility)
    error_message = "visibility must be private or public."
  }
}
