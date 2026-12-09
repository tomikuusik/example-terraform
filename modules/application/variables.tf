variable "key" {
  description = "Application key: letters, digits, - _ . :, not only digits."
  type        = string
  nullable    = false

  validation {
    condition     = can(regex("^[A-Za-z0-9_.:-]+$", var.key)) && !can(regex("^[0-9]+$", var.key))
    error_message = "Application key '${var.key}': letters, digits, - _ . : and at least one non-digit."
  }
}

variable "name" {
  description = "Application name."
  type        = string
  nullable    = false

  validation {
    condition     = length(trimspace(var.name)) > 0
    error_message = "Application ${var.key}: the name is empty."
  }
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
  description = "Application tags: lower-case letters, digits, . _ + # -."
  type        = set(string)
  default     = []
  nullable    = false

  validation {
    condition     = alltrue([for t in var.tags : can(regex("^[a-z0-9._+#-]+$", t))])
    error_message = "Application ${var.key}: tags take lower-case letters, digits, . _ + # -: ${join(", ", [for t in var.tags : t if !can(regex("^[a-z0-9._+#-]+$", t))])}."
  }
}

variable "projects" {
  description = "Keys of its projects: module.<project>.key, so each project exists first."
  type        = set(string)
  nullable    = false

  validation {
    condition     = alltrue([for p in var.projects : length(trimspace(p)) > 0])
    error_message = "Application ${var.key}: a project key is empty."
  }
}
