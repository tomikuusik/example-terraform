variable "description" {
  type        = string
  description = "Description; null: none."
  default     = null
}

variable "key" {
  type        = string
  description = "Application key."
  nullable    = false
}

variable "name" {
  type        = string
  description = "Application name."
  nullable    = false
}

variable "projects" {
  type        = set(string)
  description = "Keys of its projects."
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
