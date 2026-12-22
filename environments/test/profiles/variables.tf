variable "adopt" {
  type = object({
    quality_profiles = optional(map(string), {})
  })
  description = "What exists on this instance and is imported when the data holds it: <language>/<name> => profile key. Written by the bootstrap (adopt.auto.tfvars.json)."
  default     = {}
  nullable    = false
}

variable "sonar_host" {
  type        = string
  description = "URL of the test instance."
  default     = "https://sonarqube-test.example.com"
  nullable    = false
}
