variable "key" {
  description = "Portfolio key."
  type        = string
}

variable "name" {
  description = "Portfolio name."
  type        = string
}

variable "description" {
  description = "Description."
  type        = string
}

variable "visibility" {
  description = "private or public."
  type        = string
  default     = "private"
  nullable    = false
}

variable "selection_mode" {
  description = "MANUAL, REGEXP, TAGS or REST."
  type        = string
  default     = "MANUAL"
  nullable    = false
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
  type        = list(string)
  default     = []
  nullable    = false
}

variable "applications" {
  description = "Keys of its applications: module.<application>.key."
  type        = list(string)
  default     = []
  nullable    = false
}
