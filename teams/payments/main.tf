module "team" {
  source = "../../modules/team"

  name     = basename(path.module)
  gate     = var.platform.quality_gates.standard
  profiles = [var.platform.quality_profiles.company_java]

  projects = {
    "payments:api" = { name = "Payments API" }
    "payments:ledger" = {
      name   = "Ledger"
      gate   = var.platform.quality_gates.strict
      access = { auditors = "viewers" }
    }
    "payments:reports" = { name = "Reports" }
  }
}

resource "sonarqube_project_links" "repository" {
  for_each = module.team.projects

  project_key = each.value.project
  name        = "Repository"
  url         = "https://github.com/acme/${split(":", each.key)[1]}"
}
