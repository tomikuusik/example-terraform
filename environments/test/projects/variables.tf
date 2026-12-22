variable "adopt" {
  type = object({
    projects     = optional(set(string), [])
    applications = optional(set(string), [])
    portfolios   = optional(set(string), [])
  })
  description = "What exists on this instance and is imported when the data holds it: project, application and portfolio keys. Written by the bootstrap (adopt.auto.tfvars.json)."
  default     = {}
  nullable    = false
}

variable "sonar_host" {
  type        = string
  description = "URL of the test instance."
  default     = "https://sonarqube-test.example.com"
  nullable    = false
}
