variable "ci_webhook_secret" {
  type        = string
  description = "The secret of the webhook CI."
  sensitive   = true
}

variable "platform" {
  type        = any
  description = "What the platform shares: the outputs of platform/."
}
