# ⑥ VIEWS: applications and portfolios, from config/applications and config/portfolios. They list
# projects, so they reference the project modules (and are created after them).
resource "sonarqube_application" "this" {
  for_each    = var.data.views.applications
  key         = each.key
  name        = each.value.name
  description = try(each.value.description, null)
  visibility  = try(each.value.visibility, "private")
  tags        = try(each.value.tags, [])
  projects    = [for p in each.value.projects : module.project[p].key]
}

resource "sonarqube_portfolio" "this" {
  for_each       = var.data.views.portfolios
  key            = each.key
  name           = each.value.name
  description    = each.value.description
  visibility     = try(each.value.visibility, "private")
  selection_mode = try(each.value.selection_mode, "MANUAL") # NONE, MANUAL, TAGS, REGEXP, REST
  regexp         = try(each.value.regexp, null)
  tags           = try(each.value.tags, null)
  applications   = [for a in try(each.value.applications, []) : sonarqube_application.this[a].key]

  dynamic "selected_projects" {
    for_each = each.value.projects
    content {
      project_key = module.project[selected_projects.value].key
    }
  }
}
