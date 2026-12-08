variable "name" {
  description = "Gate name."
  type        = string
}

variable "is_default" {
  description = "The instance's default gate."
  type        = bool
  default     = false
  nullable    = false
}

variable "conditions" {
  description = "Conditions: metric key, operator (GT, LT), error threshold."
  type        = list(object({ metric = string, op = string, threshold = string }))
  default     = []
  nullable    = false
}

variable "cleanup_exempt" {
  description = "Not a cleanup candidate until then (tools/candidates.py): \"<reason> until <YYYY-MM-DD>\". No effect on SonarQube."
  type        = string
  default     = null

  validation {
    condition     = var.cleanup_exempt == null || can(regex("^\\S.* until \\d{4}-\\d{2}-\\d{2}$", var.cleanup_exempt))
    error_message = "cleanup_exempt must be \"<reason> until <YYYY-MM-DD>\"."
  }
}
