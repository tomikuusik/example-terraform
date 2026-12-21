mock_provider "sonarqube" {}

variables {
  adopt = {}
}

override_module {
  target = module.platform_data
  outputs = {
    quality_gates        = { Strict = { is_default = true }, Loose = {} }
    quality_profiles     = { java = { "Team Java" = { parent = "Sonar way" } } }
    permission_templates = { "Default template" = { default = true, groups = { sonar-users = ["user"] } } }
    settings             = { "sonar.a" = { value = "1" }, "sonar.core.serverBaseURL" = { value = "https://shared.example.com" } }
    secured_settings     = ["sonar.x.secured"]
    new_code_period      = { type = "NUMBER_OF_DAYS", value = "30" }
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

  variables {
    secured_setting_values = { "sonar.x.secured" = "s3cret" }
  }

  assert {
    condition     = module.platform.quality_gates == ["Loose", "Strict"]
    error_message = "the gates of data/platform: ${jsonencode(module.platform.quality_gates)}"
  }
  assert {
    condition     = keys(module.platform.quality_profiles) == ["java/Team Java"] && keys(module.platform.permission_templates) == ["Default template"]
    error_message = "the profiles and permission templates of data/platform"
  }
  assert {
    condition     = module.platform.portfolios == ["manual", "team-alpha"]
    error_message = "the team portfolios and the portfolios of data/projects: ${jsonencode(module.platform.portfolios)}"
  }
  assert {
    condition     = module.platform.new_code_period == "NUMBER_OF_DAYS" && module.platform.github_integrations == keys(local.github_integrations)
    error_message = "the new code definition of data/platform and the GitHub integrations of this environment"
  }
  assert {
    condition     = module.platform.settings == ["sonar.a", "sonar.core.serverBaseURL", "sonar.x.secured"]
    error_message = "the settings and the secured settings of data/platform: ${jsonencode(module.platform.settings)}"
  }
}

run "the_environment_sets_its_own_base_url" {
  command = plan

  variables {
    sonar_host             = "https://sonarqube-test.example.com"
    secured_setting_values = { "sonar.x.secured" = "s3cret" }
  }

  assert {
    condition     = local.settings["sonar.core.serverBaseURL"].value == "https://sonarqube-test.example.com" && local.settings["sonar.a"].value == "1"
    error_message = "the environment's value wins over the shared one, the rest is shared: ${jsonencode(local.settings)}"
  }
}
