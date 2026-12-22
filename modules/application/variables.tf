variable "description" {
  type        = string
  description = "What the application is."
  default     = null
}

variable "key" {
  type        = string
  description = "Application key."
  nullable    = false
}

variable "name" {
  type        = string
  description = "Display name."
  nullable    = false
}

variable "projects" {
  type        = set(string)
  description = "The keys of its projects."
  nullable    = false
}

variable "tags" {
  type        = set(string)
  description = "Application tags."
  default     = []
  nullable    = false
}

variable "visibility" {
  type        = string
  description = "private or public."
  default     = "private"
  nullable    = false
}
