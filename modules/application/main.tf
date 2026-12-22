resource "sonarqube_application" "this" {
  key         = var.key
  name        = var.name
  description = var.description
  visibility  = var.visibility
  tags        = var.tags
  projects    = var.projects

  lifecycle {
    destroy = false
  }
}
