variable "key" {
  description = "Portfolio key."
  type        = string
  nullable    = false

  validation {
    condition     = trimspace(var.key) != ""
    error_message = "key must not be empty."
  }
}

variable "name" {
  description = "Portfolio name."
  type        = string
  nullable    = false

  validation {
    condition     = trimspace(var.name) != ""
    error_message = "name must not be empty."
  }
}

variable "description" {
  description = "Description."
  type        = string
  default     = ""
  nullable    = false
}

variable "visibility" {
  description = "private or public."
  type        = string
  default     = "private"
  nullable    = false

  validation {
    condition     = contains(["private", "public"], var.visibility)
    error_message = "visibility must be private or public."
  }
}

variable "selection_mode" {
  description = "NONE (no projects of its own: applications only), MANUAL, REGEXP, TAGS or REST."
  type        = string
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

variable "regexp" {
  description = "Project key regex for selection_mode REGEXP."
  type        = string
  default     = null
}

variable "tags" {
  description = "Project tags for selection_mode TAGS."
  type        = list(string)
  default     = null
}

variable "projects" {
  description = "Keys of its projects for selection_mode MANUAL: module.<project>.key."
  type        = set(string)
  default     = []
  nullable    = false
}

variable "applications" {
  description = "Keys of its applications: module.<application>.key."
  type        = set(string)
  default     = []
  nullable    = false
}
