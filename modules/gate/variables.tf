variable "cleanup_exempt" {
  type        = string
  description = "Not a cleanup candidate until then (tools/candidates.py): \"<reason> until <YYYY-MM-DD>\". No effect on SonarQube."
  default     = null

  validation {
    condition     = var.cleanup_exempt == null || can(formatdate("YYYY", "${regex("^\\S.* until (\\d{4}-\\d{2}-\\d{2})$", var.cleanup_exempt)[0]}T00:00:00Z"))
    error_message = "cleanup_exempt must be \"<reason> until <YYYY-MM-DD>\", with a date that exists."
  }
}

variable "conditions" {
  type        = map(object({ op = string, threshold = string }))
  description = "Conditions: metric key => operator (GT, LT) and error threshold. Keyed by metric, so their order in the file plans no change."
  default     = {}
  nullable    = false

  validation {
    condition     = alltrue([for m in keys(var.conditions) : length(trimspace(m)) > 0])
    error_message = "Gate ${var.name}: a condition's metric key is empty."
  }
  validation {
    condition     = alltrue([for c in values(var.conditions) : contains(["GT", "LT"], c.op)])
    error_message = "Gate ${var.name}: a condition's op must be GT or LT."
  }
}

variable "is_default" {
  type        = bool
  description = "The instance's default gate."
  default     = false
  nullable    = false
}

variable "name" {
  type        = string
  description = "Gate name: up to 100 characters, not the built-in \"Sonar way\"."
  nullable    = false

  validation {
    condition     = length(trimspace(var.name)) > 0 && length(var.name) <= 100
    error_message = "Gate name '${var.name}': 1 to 100 characters."
  }
  validation {
    condition     = lower(trimspace(var.name)) != "sonar way"
    error_message = "Gate name '${var.name}': the built-in gate is not managed here."
  }
}
