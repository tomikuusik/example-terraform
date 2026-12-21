mock_provider "sonarqube" {}

variables {
  quality_gates = {
    Strict = { is_default = true, conditions = { new_coverage = { op = "LT", threshold = "80" } } }
    Loose  = {}
  }
  quality_profiles = {
    java = {
      "Team Java" = {
        parent  = "Sonar way"
        editors = { groups = ["leads"], users = ["alice"] }
      }
    }
    py = { Team = {} }
  }
  permission_templates = {
    "Default template" = { default = true, groups = { sonar-users = ["codeviewer", "user"] } }
    Payments           = { project_key_pattern = "payments\\..*", groups = { payments = ["admin"] } }
  }
  settings = {
    "sonar.a" = { value = "1" }
    "sonar.b" = { values = ["x", "y"] }
    "sonar.c" = { field_values = [{ k = "v" }] }
    "sonar.d" = null
  }
  secured_settings       = ["sonar.x.secured"]
  secured_setting_values = { "sonar.x.secured" = "s3cret" }
  new_code_period        = { type = "NUMBER_OF_DAYS", value = "30" }
  github_integrations    = { github = { url = "https://api.github.com", app_id = "1", client_id = "c" } }
  github_secrets         = { github = { client_secret = "s", private_key = "k" } }
  portfolios = {
    team-alpha = { name = "Team alpha", selection_mode = "TAGS", tags = ["team-alpha"] }
    manual     = { name = "Manual", selection_mode = "MANUAL", projects = ["a", "b"], applications = ["app"] }
  }
}

run "one_resource_per_key" {
  command = plan

  assert {
    condition     = keys(sonarqube_qualitygate.this) == ["Loose", "Strict"] && sonarqube_qualitygate.this["Strict"].is_default
    error_message = "one gate per name"
  }
  assert {
    condition     = keys(sonarqube_qualityprofile.this) == ["java/Team Java", "py/Team"] && sonarqube_qualityprofile.this["java/Team Java"].language == "java"
    error_message = "one profile per <language>/<name>: ${jsonencode(keys(sonarqube_qualityprofile.this))}"
  }
  assert {
    condition     = keys(sonarqube_qualityprofile_usergroup_association.this) == ["java/Team Java/group:leads", "java/Team Java/user:alice"]
    error_message = "one editor grant per group and user: ${jsonencode(keys(sonarqube_qualityprofile_usergroup_association.this))}"
  }
  assert {
    condition     = keys(sonarqube_permission_template_default.this) == ["TRK"] && keys(sonarqube_permissions.template) == ["Default template/sonar-users", "Payments/payments"]
    error_message = "the default template for projects, and one grant per template and group"
  }
  assert {
    condition     = keys(sonarqube_setting.this) == ["sonar.a", "sonar.b", "sonar.c"] && sonarqube_setting.this["sonar.b"].values == tolist(["x", "y"])
    error_message = "one setting per key, a null entry is not managed: ${jsonencode(keys(sonarqube_setting.this))}"
  }
  assert {
    condition     = keys(sonarqube_secured_setting.this) == ["sonar.x.secured"] && keys(sonarqube_new_code_periods.this) == ["instance"] && keys(sonarqube_alm_github.this) == ["github"]
    error_message = "the secured setting, the new code definition and the GitHub integration"
  }
  assert {
    condition     = length(sonarqube_portfolio.this["manual"].selected_projects) == 2 && sonarqube_portfolio.this["team-alpha"].tags == tolist(["team-alpha"])
    error_message = "portfolios select by project or by tag"
  }
}

run "nothing_by_default" {
  command = plan

  variables {
    quality_gates          = {}
    quality_profiles       = {}
    permission_templates   = {}
    settings               = {}
    secured_settings       = []
    secured_setting_values = {}
    new_code_period        = null
    github_integrations    = {}
    github_secrets         = {}
    portfolios             = {}
  }

  assert {
    condition     = length(sonarqube_qualitygate.this) + length(sonarqube_permission_template_default.this) + length(sonarqube_new_code_periods.this) + length(sonarqube_setting.this) == 0
    error_message = "empty data manages nothing"
  }
}

run "rejects_two_default_templates" {
  command = plan

  variables {
    permission_templates = { a = { default = true }, b = { default = true } }
  }

  expect_failures = [var.permission_templates]
}

run "rejects_two_default_gates_and_two_default_profiles_of_a_language" {
  command = plan

  variables {
    quality_gates    = { A = { is_default = true }, B = { is_default = true } }
    quality_profiles = { java = { A = { is_default = true }, B = { is_default = true } }, py = { A = { is_default = true } } }
  }

  expect_failures = [var.quality_gates, var.quality_profiles]
}

run "rejects_an_unknown_permission" {
  command = plan

  variables {
    permission_templates = { a = { groups = { g = ["browse"] } } }
  }

  expect_failures = [var.permission_templates]
}

run "rejects_a_setting_with_two_kinds" {
  command = plan

  variables {
    settings = { "sonar.a" = { value = "1", values = ["1"] } }
  }

  expect_failures = [var.settings]
}

run "rejects_a_secured_setting_without_a_value" {
  command = plan

  variables {
    secured_setting_values = {}
  }

  expect_failures = [sonarqube_secured_setting.this["sonar.x.secured"]]
}

run "rejects_a_github_integration_without_secrets" {
  command = plan

  variables {
    github_secrets = {}
  }

  expect_failures = [sonarqube_alm_github.this["github"]]
}

run "rejects_an_unknown_gate_operator_and_selection_mode" {
  command = plan

  variables {
    quality_gates = { Strict = { conditions = { coverage = { op = "EQ", threshold = "1" } } } }
    portfolios    = { p = { name = "P", selection_mode = "ALL" } }
  }

  expect_failures = [var.quality_gates, var.portfolios]
}
