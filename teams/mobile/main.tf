module "team" {
  source = "../../modules/team"

  name = basename(path.module)
  gate = var.platform.quality_gates.standard

  projects = {
    "mobile:app" = { name = "Mobile app" }
  }
}

resource "sonarqube_webhook" "ci" {
  project = module.team.projects["mobile:app"].project
  name    = "CI"
  url     = "https://ci.example.com/hook"
  secret  = var.ci_webhook_secret
}
