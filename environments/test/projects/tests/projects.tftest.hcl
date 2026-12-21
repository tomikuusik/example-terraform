mock_provider "sonarqube" {}

override_module {
  target = module.projects_data
  outputs = {
    projects = {
      "acme:billing" = { name = "Billing", team = "alpha", visibility = "private", tags = ["team-alpha"], gate = "Strict", profiles = { java = "Team Java" }, alm = "github", repo = "acme/billing", monorepo = false }
      web            = { name = "Web", team = "beta", visibility = "public", tags = ["team-beta"], gate = null, profiles = {}, alm = null, repo = null, monorepo = false }
    }
    applications = {
      shop = { name = "Shop", description = "", visibility = "private", tags = [], projects = ["acme:billing", "web"] }
    }
  }
}

run "one_project_module_per_key" {
  command = plan

  assert {
    condition     = keys(module.project) == ["acme:billing", "web"]
    error_message = "one module.project per project key: ${jsonencode(keys(module.project))}"
  }
  assert {
    condition     = keys(module.application) == ["shop"]
    error_message = "one module.application per application key"
  }
}
