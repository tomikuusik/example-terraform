variable "enabled" {
  description = "Which features the SonarQube edition has. Data for a disabled feature is skipped (the root warns)."
  type        = object({ applications = bool, portfolios = bool })
}

variable "projects" {
  description = "Project key => key, from module.project_factory.projects (carries the dependency)."
  type        = map(string)
}

variable "applications" {
  description = "Application key => decoded config/applications/<key>.yaml."
  type = map(object({
    name        = string
    description = optional(string)
    visibility  = optional(string, "private")
    tags        = optional(list(string), [])
    projects    = optional(list(string), [])
  }))
  default = {}
}

variable "portfolios" {
  description = "Portfolio key => decoded config/portfolios/<key>.yaml."
  type = map(object({
    name           = string
    description    = string
    visibility     = optional(string, "private")
    selection_mode = optional(string, "MANUAL") # NONE, MANUAL, TAGS, REGEXP, REST
    regexp         = optional(string)
    tags           = optional(list(string))
    projects       = optional(list(string), [])
    applications   = optional(list(string), [])
  }))
  default = {}
}
