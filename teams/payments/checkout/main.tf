locals {
  key = "payments:checkout"
}

module "platform" {
  source = "../../../modules/platform"

  quality_gates = {
    Checkout = {
      conditions = {
        new_violations = { op = "GT", threshold = "0" }
        new_coverage   = { op = "LT", threshold = "90" }
      }
    }
  }
}

# public: the testbed's catch-all permission template gives nobody but old-team access to a new private project.
module "project" {
  source = "../../../modules/project"

  key        = local.key
  name       = "Checkout"
  visibility = "public"
  tags       = ["module", "team-payments"]
  gate       = "Checkout"
  profiles   = { java = "Team Java" }

  depends_on = [module.platform]
}

resource "sonarqube_permissions" "users" {
  project_key = module.project.key
  group_name  = "sonar-users"
  permissions = ["issueadmin"]
}

resource "sonarqube_project_links" "docs" {
  project_key = module.project.key
  name        = "Docs"
  url         = "https://example.com/docs"
}

resource "sonarqube_webhook" "ci" {
  project = module.project.key
  name    = "CI"
  url     = "https://ci.example.com/hook"
}
