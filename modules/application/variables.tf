variable "application" {
  type = object({
    name        = string
    description = optional(string)
    visibility  = optional(string, "private")
    tags        = optional(set(string), [])
    projects    = set(string)
  })
  description = "The application: name, description, visibility (private or public), tags and the keys of its projects."
  nullable    = false
}

variable "key" {
  type        = string
  description = "Application key."
  nullable    = false
}
