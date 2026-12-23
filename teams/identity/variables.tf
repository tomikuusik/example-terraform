variable "platform" {
  type = object({
    quality_gates    = map(object({ name = string }))
    quality_profiles = map(object({ language = string, name = string, revision = string }))
  })
  description = "What the platform shares: the outputs of platform/."
}
