variable "key" {
  description = "Application key."
  type        = string
}

variable "name" {
  description = "Application name."
  type        = string
}

variable "description" {
  description = "Description; null: none."
  type        = string
  default     = null
}

variable "visibility" {
  description = "private or public."
  type        = string
  default     = "private"
  nullable    = false
}

variable "tags" {
  description = "Application tags."
  type        = list(string)
  default     = []
  nullable    = false
}

variable "projects" {
  description = "Keys of its projects: module.<project>.key, so each project exists first."
  type        = list(string)
}
