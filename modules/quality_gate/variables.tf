variable "conditions" {
  type        = map(object({ op = string, threshold = string }))
  description = "Metric key => when the gate fails: the metric is GT (above) or LT (below) the threshold."
  nullable    = false

  validation {
    condition     = length(var.conditions) > 0 && alltrue([for condition in var.conditions : contains(["GT", "LT"], condition.op)])
    error_message = "The quality gate ${var.name} needs a condition, and the op of each is GT or LT."
  }
}

variable "name" {
  type        = string
  description = "Name of the gate."
  nullable    = false
}
