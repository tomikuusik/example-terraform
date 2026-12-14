variable "applications" {
  type        = any
  description = "Application key => key of the created application (module.applications.all)."
}

variable "projects" {
  type        = any
  description = "Project key => key of the created project (the teams' projects outputs)."
}
