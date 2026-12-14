variable "description" {
  type        = string
  description = "Description; null: none."
  default     = null
}

variable "key" {
  type        = string
  description = "Application key: letters, digits, - _ . :, not only digits."
  nullable    = false

  validation {
    condition     = can(regex("^[A-Za-z0-9_.:-]+$", var.key)) && !can(regex("^[0-9]+$", var.key))
    error_message = "Application key '${var.key}': letters, digits, - _ . : and at least one non-digit."
  }
}

variable "name" {
  type        = string
  description = "Application name."
  nullable    = false

  validation {
    condition     = length(trimspace(var.name)) > 0
    error_message = "Application ${var.key}: the name is empty."
  }
}

variable "projects" {
  type        = set(string)
  description = "Keys of its projects: module.<project>.key, so each project exists first."
  nullable    = false

  validation {
    condition     = alltrue([for p in var.projects : length(trimspace(p)) > 0])
    error_message = "Application ${var.key}: a project key is empty."
  }
}

variable "tags" {
  type        = set(string)
  description = "Application tags: lower-case letters, digits, . _ + # -."
  default     = []
  nullable    = false

  validation {
    condition     = alltrue([for t in var.tags : can(regex("^[a-z0-9._+#-]+$", t))])
    error_message = "Application ${var.key}: tags take lower-case letters, digits, . _ + # -: ${join(", ", [for t in var.tags : t if !can(regex("^[a-z0-9._+#-]+$", t))])}."
  }
}

variable "visibility" {
  type        = string
  description = "private or public."
  default     = "private"
  nullable    = false
}
