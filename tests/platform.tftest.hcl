# Unit tests for instance-wide resources (modules/platform) - no SonarQube needed.
mock_provider "sonarqube" {
  mock_resource "sonarqube_permission_template" {
    defaults = { id = "tpl-1" }
  }
  mock_resource "sonarqube_qualityprofile" {
    defaults = { key = "qp-1" }
  }
}

variables {
  conventions = {
    permission_sets = { admin = ["admin", "user"] }
    standard_groups = { "ACME.SonarQube Admin" = "admin" }
    standard_tags   = []
  }
  quality_gates = {
    acme-default = {
      name       = "ACME Default"
      is_default = true
      conditions = [{ metric = "new_violations", op = "GT", threshold = "0" }]
      editors    = { groups = ["ACME.Team A"], users = ["ci-a"] }
    }
  }
  quality_profiles = {
    java = {
      acme-java = {
        name     = "ACME Java"
        language = "java"
        rules = {
          activate   = { "java:S138" = { severity = "MAJOR", params = { max = "50" } }, "java:acme_rule" = {} }
          deactivate = ["java:S1135"]
        }
        editors = { groups = ["ACME.Team A"] }
      }
    }
  }
  custom_rules = {
    acme_rule = { name = "Acme rule", template_key = "java:S124", markdown_description = "d", params = { regularExpression = "x" } }
  }
  instance = {
    settings         = { "sonar.plugins.risk.consent" = "ACCEPTED" }
    secured_settings = ["sonar.auth.github.clientSecret.secured"]
    new_code_period  = { type = "NUMBER_OF_DAYS", value = "30" }
    plugins          = ["checkstyle"]
  }
  secured_settings = { "sonar.auth.github.clientSecret.secured" = "dummy" }
  alm = {
    acme-github = { type = "github", url = "https://github.acme.example/api/v3", app_id = "1", client_id = "c" }
    acme-gitlab = { type = "gitlab", url = "https://gitlab.acme.example/api/v4" }
  }
  alm_secrets = {
    acme-github = { client_secret = "d", private_key = "d", webhook_secret = "d" }
    acme-gitlab = { personal_access_token = "d" }
  }
  demo_groups = ["ACME.Team A"]
  demo_users = {
    ci-a = { groups = ["ACME.Team A"], tokens = { ci = {} } }
  }
}

run "everything_from_data" {
  command = plan

  assert {
    condition     = sonarqube_qualityprofile_activate_rule.this["java/acme-java|java:S138"].params == "max=50"
    error_message = "Rule params must be rendered as k=v;k2=v2."
  }
  assert {
    condition     = length(sonarqube_qualityprofile_deactivate_rule.this) == 1 && length(sonarqube_qualityprofile_usergroup_association.this) == 1
    error_message = "Deactivations and profile editors must be created."
  }
  assert {
    condition     = length(sonarqube_qualitygate_usergroup_association.this) == 2
    error_message = "One gate editor association per group and per user."
  }
  assert {
    condition     = sonarqube_rule.this["acme_rule"].params == "regularExpression=x"
    error_message = "Custom rule params must be rendered."
  }
  assert {
    condition     = keys(sonarqube_alm_github.this) == ["acme-github"] && keys(sonarqube_alm_gitlab.this) == ["acme-gitlab"]
    error_message = "Each integration must land in the resource of its type."
  }
  assert {
    condition     = output.alm_types == { acme-github = "github", acme-gitlab = "gitlab" }
    error_message = "alm_types output must map key => type."
  }
  assert {
    condition     = sonarqube_user_token.demo["ci-a/ci"].type == "USER_TOKEN" && length(sonarqube_group_member.demo) == 1
    error_message = "Tokens default to USER_TOKEN; group memberships come from demo_users."
  }
  assert {
    condition     = sonarqube_permission_template_default.projects.template_id == "tpl-1" && length(sonarqube_plugin.this) == 1
    error_message = "The managed template must be the project default; plugins come from instance.plugins."
  }
}

run "missing_secured_value_fails" {
  command = plan
  variables {
    secured_settings = {}
  }
  expect_failures = [sonarqube_secured_setting.this]
}

run "severity_on_custom_rule_activation_fails" {
  command = plan
  variables {
    quality_profiles = {
      java = {
        acme-java = {
          name     = "ACME Java"
          language = "java"
          rules    = { activate = { "java:acme_rule" = { severity = "MAJOR" } } }
        }
      }
    }
  }
  expect_failures = [sonarqube_qualityprofile_activate_rule.this]
}
