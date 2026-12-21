mock_provider "sonarqube" {}

override_module {
  target = module.platform_data
  outputs = {
    quality_gates        = { Strict = { is_default = true }, Loose = {} }
    quality_profiles     = { java = { "Team Java" = { parent = "Sonar way" } } }
    permission_templates = { "Default template" = { default = true, groups = { sonar-users = ["user"] } } }
    settings             = { "sonar.a" = { value = "1" }, "sonar.core.serverBaseURL" = { value = "https://shared.example.com" } }
    secured_settings     = []
    new_code_period      = null
  }
}

override_module {
  target = module.projects_data
  outputs = {
    team_portfolios = { team-alpha = { name = "Team alpha", selection_mode = "TAGS", tags = ["team-alpha"] } }
    portfolios      = { manual = { name = "Manual", selection_mode = "MANUAL", projects = ["web"] } }
  }
}

run "the_data_reaches_the_platform_module" {
  command = plan

  assert {
    condition     = module.platform.quality_gates == ["Loose", "Strict"]
    error_message = "the gates of data/platform: ${jsonencode(module.platform.quality_gates)}"
  }
  assert {
    condition     = keys(module.platform.quality_profiles) == ["java/Team Java"] && keys(module.platform.permission_templates) == ["Default template"]
    error_message = "the profiles and permission templates of data/platform"
  }
  assert {
    condition     = keys(local.portfolios) == ["manual", "team-alpha"]
    error_message = "the team portfolios and the portfolios of data/projects: ${jsonencode(keys(local.portfolios))}"
  }
}

run "the_environment_sets_its_own_base_url" {
  command = plan

  variables {
    sonar_host = "https://sonarqube-test.example.com"
  }

  assert {
    condition     = local.settings["sonar.core.serverBaseURL"].value == "https://sonarqube-test.example.com" && local.settings["sonar.a"].value == "1"
    error_message = "the environment's value wins over the shared one, the rest is shared: ${jsonencode(local.settings)}"
  }
}
