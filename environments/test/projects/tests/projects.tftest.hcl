mock_provider "sonarqube" {}

variables {
  adopt = {}
}

override_module {
  target = module.projects_data
  outputs = {
    projects = {
      "acme:billing" = { name = "Billing", team = "alpha", visibility = "private", tags = ["team-alpha"], gate = "Strict", profiles = { java = "Team Java" }, alm = "github", repo = "acme/billing", monorepo = false, summary_comment_enabled = false }
      web            = { name = "Web", team = "beta", visibility = "public", tags = ["team-beta"], gate = null, profiles = {}, alm = null, repo = null, monorepo = false, summary_comment_enabled = null }
    }
    applications = {
      shop = { name = "Shop", description = "", visibility = "private", tags = [], projects = ["acme:billing", "web", "not-in-the-data"] }
    }
    team_portfolios = { team-alpha = { name = "Team alpha", selection_mode = "TAGS", tags = ["team-alpha"] } }
    portfolios      = { manual = { name = "Manual", selection_mode = "MANUAL", projects = ["web"], applications = ["shop"] } }
  }
}

run "one_module_per_key" {
  command = plan

  assert {
    condition     = { for key, project in module.project : key => project.key } == { "acme:billing" = "acme:billing", web = "web" }
    error_message = "one module.project per project key, with that key: ${jsonencode(keys(module.project))}"
  }
  assert {
    condition     = { for key, application in module.application : key => application.key } == { shop = "shop" }
    error_message = "one module.application per application key, also when it lists a project that the data does not hold"
  }
  assert {
    condition     = { for key, portfolio in module.portfolio : key => portfolio.key } == { manual = "manual", team-alpha = "team-alpha" }
    error_message = "one module.portfolio per team portfolio and per portfolio of data/projects: ${jsonencode(keys(module.portfolio))}"
  }
}
