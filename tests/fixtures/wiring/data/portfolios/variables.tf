variable "projects" {
  description = "Project key => key of the created project (the teams' projects outputs)."
  type        = any
}

variable "applications" {
  description = "Application key => key of the created application (module.applications.all)."
  type        = any
}
