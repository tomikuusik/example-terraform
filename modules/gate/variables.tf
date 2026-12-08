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
