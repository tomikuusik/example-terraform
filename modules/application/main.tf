resource "sonarqube_application" "this" {
  key         = var.key
  name        = var.application.name
  description = var.application.description
  visibility  = var.application.visibility
  tags        = var.application.tags
  projects    = var.application.projects
}
