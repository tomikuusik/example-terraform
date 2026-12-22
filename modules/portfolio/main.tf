resource "sonarqube_portfolio" "this" {
  key            = var.key
  name           = var.name
  description    = var.description
  visibility     = var.visibility
  selection_mode = var.selection_mode
  regexp         = var.regexp
  tags           = var.tags
  applications   = var.applications

  dynamic "selected_projects" {
    for_each = var.projects

    content {
      project_key = selected_projects.value
    }
  }

  lifecycle {
    destroy = false

    # The provider replaces a portfolio when its visibility changes, and the old one is still there.
    ignore_changes = [visibility]
  }
}

check "visibility_is_set_at_creation" {
  assert {
    condition     = sonarqube_portfolio.this.visibility == var.visibility
    error_message = "Portfolio ${var.key}: visibility is \"${var.visibility}\" in the data but \"${sonarqube_portfolio.this.visibility}\" in SonarQube, and the apply ignores a later change. Change it in SonarQube, or set the data back."
  }
}
