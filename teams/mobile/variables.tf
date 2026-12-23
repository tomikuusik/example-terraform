variable "ci_webhook_secret" {
  type        = string
  description = "The secret of the webhook CI."
  sensitive   = true
}

variable "platform" {
  type = object({
    quality_gates    = map(object({ name = string }))
    quality_profiles = map(object({ language = string, name = string, revision = string }))
  })
  description = "What the platform shares: the outputs of platform/."
}
