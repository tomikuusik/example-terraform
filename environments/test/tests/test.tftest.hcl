mock_provider "sonarqube" {}

variables {
  adopt                  = {}
  secured_setting_values = { "sonar.x.secured" = "s3cret" }
  github_secrets         = { github = { client_secret = "s", private_key = "k" } } # one entry per key of local.github_integrations
}

override_module {
  target = module.platform_data
  outputs = {
    quality_gates        = { Strict = { is_default = true }, Loose = {} }
    permission_templates = { "Default template" = { default = true, groups = { sonar-users = ["user"] } } }
    settings             = { "sonar.a" = { value = "1" }, "sonar.core.serverBaseURL" = { value = "https://shared.example.com" } }
    secured_settings     = ["sonar.x.secured"]
    new_code_period      = { type = "NUMBER_OF_DAYS", value = "30" }
    quality_profiles = {
      java = {
        Base = { built_in_parent = "Sonar way", activate = { "java:S100" = { severity = "MAJOR" } } }
        Team = { parent = "Base", deactivate = ["java:S100"] }
      }
    }
  }
}

override_module {
  target = module.projects_data
  outputs = {
    projects = {
      "tofu-test:billing" = { name = "Billing", team = "alpha", visibility = "private", tags = ["team-alpha"], gate = "Strict", profiles = { java = "Team" }, alm = "github", repo = "acme/billing", monorepo = false, summary_comment_enabled = false, access = {}, webhooks = { CI = "https://ci.example.com" }, links = {}, permissions = {}, new_code_days = 30 }
      web                 = { name = "Web", team = "beta", visibility = "public", tags = ["team-beta"], gate = null, profiles = {}, alm = null, repo = null, monorepo = false, summary_comment_enabled = null, access = {}, webhooks = {}, links = {}, permissions = {}, new_code_days = null }
    }
    applications = {
      shop = { name = "Shop", description = "", visibility = "private", tags = [], projects = ["tofu-test:billing", "web", "not-in-the-data"] }
    }
    team_portfolios = { team-alpha = { name = "Team alpha", selection_mode = "TAGS", tags = ["team-alpha"] } }
    portfolios      = { manual = { name = "Manual", selection_mode = "MANUAL", projects = ["web"], applications = ["shop"] } }
  }
}

run "the_platform_data_reaches_its_modules" {
  command = plan

  assert {
    condition     = module.platform.quality_gates == keys(local.quality_gates) && keys(module.platform.permission_templates) == keys(local.permission_templates)
    error_message = "the gates and permission templates of platform/"
  }
  assert {
    condition     = module.platform.new_code_period == "NUMBER_OF_DAYS" && module.platform.github_integrations == keys(local.github_integrations)
    error_message = "the new code definition of platform/ and the GitHub integrations of this environment"
  }
  assert {
    condition     = length(setsubtract(["sonar.a", "sonar.core.serverBaseURL", "sonar.x.secured"], module.platform.settings)) == 0
    error_message = "the settings and the secured settings of platform/: ${jsonencode(module.platform.settings)}"
  }
  assert {
    condition     = module.quality_profiles.depths == { "java/Base" = 0, "java/Team" = 1 }
    error_message = "the quality profiles of platform/, with their rules by inheritance depth: ${jsonencode(module.quality_profiles.depths)}"
  }
}

run "the_environment_sets_its_own_base_url" {
  command = plan

  assert {
    condition     = local.settings["sonar.core.serverBaseURL"].value != "https://shared.example.com" && local.settings["sonar.a"].value == "1"
    error_message = "the environment's value wins over the shared one, the rest is shared: ${jsonencode(local.settings)}"
  }
}

run "one_module_per_project_application_and_portfolio" {
  command = plan

  assert {
    condition     = { for key, project in module.project : key => project.key } == { "tofu-test:billing" = "tofu-test:billing", web = "web" }
    error_message = "one module.project per project key, with that key: ${jsonencode(keys(module.project))}"
  }
  assert {
    condition     = { for key, application in module.application : key => application.key } == { shop = "shop" }
    error_message = "one module.application per application key, also when it lists a project that the data does not hold"
  }
  assert {
    condition     = { for key, portfolio in module.portfolio : key => portfolio.key } == { for key in keys(local.portfolios) : key => key }
    error_message = "one module.portfolio per team portfolio and per portfolio of teams/, or none below Enterprise edition: ${jsonencode(keys(module.portfolio))}"
  }
}
