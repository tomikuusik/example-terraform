mock_provider "sonarqube" {}

variables {
  permission_sets     = { reader = ["codeviewer", "user"], admin = ["admin", "architectureadmin"] }
  standard_groups     = { sonar-users = "reader", sonar-admins = "admin" }
  standard_tags       = ["Managed"]
  project_key_pattern = "^acme:\\S+$"
  alm_keys            = ["gh"]
  gates               = { strict = { name = "Strict", is_default = true, editors = { groups = ["ignored"] } } }
  profiles            = { "java/my-java" = { name = "My Java", language = "java" } }
  profile_editors     = {}
  rule_activations = {
    "java/my-java|java:S100" = { profile = "java/my-java", rule = "java:S100" }
    "java/my-java|java:S138" = { profile = "java/my-java", rule = "java:S138", severity = "MAJOR", params = { max = "100", format = "x" } }
  }
  rule_deactivations = { "java/my-java|java:S1186" = { profile = "java/my-java", rule = "java:S1186" } }
  projects = {
    "acme:a" = {
      key         = "acme:a", name = "A", visibility = "private", quality_gate = "Strict", quality_profiles = { java = "My Java" }
      settings    = {}, multi_settings = {}, field_settings = {}, links = {}, main_branch = null, new_code_period = null
      binding     = { alm = "gh", repository = "acme/a" }
      group_roles = {}, user_roles = {}, exclude_standard_groups = [], tags = ["team1", "Service 1"], team = "s1"
    }
  }
  applications = { app = { name = "App", projects = ["acme:a"] } }
  portfolios   = {}
}

run "resources" {
  command = plan

  assert {
    condition     = keys(sonarqube_application.this) == ["app"] && keys(output.projects) == ["acme:a"]
    error_message = "no edition gating: configured views are planned"
  }
  assert {
    condition     = output.quality_gate_names == { strict = "Strict" } && output.quality_profile_names == { "java/my-java" = "My Java" }
    error_message = "slugs map to the names of the created gates and profiles"
  }
}

run "profile_rules" {
  command = plan

  assert {
    condition     = sonarqube_qualityprofile_activate_rule.this["java/my-java|java:S138"].params == "format=x;max=100" && sonarqube_qualityprofile_activate_rule.this["java/my-java|java:S100"].params == null
    error_message = "params as the provider's k=v;k=v string, null when none"
  }
  assert {
    condition     = sonarqube_qualityprofile_activate_rule.this["java/my-java|java:S138"].severity == "MAJOR" && keys(sonarqube_qualityprofile_deactivate_rule.this) == ["java/my-java|java:S1186"]
    error_message = "severity passed through; one deactivation per entry"
  }
}

run "rule_both_ways" {
  command = plan
  variables {
    rule_deactivations = { "java/my-java|java:S100" = { profile = "java/my-java", rule = "java:S100" } }
  }
  expect_failures = [var.rule_deactivations]
}

run "conventions" {
  command = plan

  assert {
    condition     = jsonencode(output.projects_resolved["acme:a"].group_permissions) == jsonencode({ sonar-admins = ["admin"], sonar-users = ["codeviewer", "user"] })
    error_message = "standard groups as permissions, architectureadmin left out: ${jsonencode(output.projects_resolved["acme:a"].group_permissions)}"
  }
  assert {
    condition     = output.projects_resolved["acme:a"].tags == tolist(["managed", "service-1", "team1"])
    error_message = "standard tags added, normalised, sorted: ${jsonencode(output.projects_resolved["acme:a"].tags)}"
  }
}

run "project_roles" {
  command = plan
  variables {
    projects = {
      "acme:b" = {
        key         = "acme:b", name = "B", visibility = "public", quality_gate = null, quality_profiles = {}
        settings    = {}, multi_settings = {}, field_settings = {}, links = {}, main_branch = null, new_code_period = null, binding = null, tags = []
        group_roles = { sonar-users = "admin", "Team X" = "reader" }, user_roles = { alice = "reader" }, exclude_standard_groups = ["sonar-admins"]
      }
    }
    applications = {}
  }
  assert {
    condition     = jsonencode(output.projects_resolved["acme:b"].group_permissions) == jsonencode({ sonar-users = ["admin"] })
    error_message = "the project's role wins, excluded groups go, public: codeviewer/user grants left out: ${jsonencode(output.projects_resolved["acme:b"].group_permissions)}"
  }
  assert {
    condition     = length(output.projects_resolved["acme:b"].user_permissions) == 0 && !contains(keys(output.projects_resolved["acme:b"].group_roles), "sonar-admins")
    error_message = "an empty grant is not managed: ${jsonencode(output.projects_resolved["acme:b"])}"
  }
}

run "unknown_set" {
  command = plan
  variables {
    projects = { "acme:a" = {
      key         = "acme:a", name = "A", visibility = "private", quality_gate = null, quality_profiles = {}
      settings    = {}, multi_settings = {}, field_settings = {}, links = {}, main_branch = null, new_code_period = null, binding = null, tags = []
      group_roles = { "Team X" = "developr" }, user_roles = {}, exclude_standard_groups = []
    } }
  }
  expect_failures = [var.projects]
}

run "unknown_user_set" {
  command = plan
  variables {
    projects = { "acme:a" = {
      key         = "acme:a", name = "A", visibility = "private", quality_gate = null, quality_profiles = {}
      settings    = {}, multi_settings = {}, field_settings = {}, links = {}, main_branch = null, new_code_period = null, binding = null, tags = []
      group_roles = {}, user_roles = { alice = "developr" }, exclude_standard_groups = []
    } }
  }
  expect_failures = [var.projects]
}

run "exclude_non_standard" {
  command = plan
  variables {
    projects = { "acme:a" = {
      key         = "acme:a", name = "A", visibility = "private", quality_gate = null, quality_profiles = {}
      settings    = {}, multi_settings = {}, field_settings = {}, links = {}, main_branch = null, new_code_period = null, binding = null, tags = []
      group_roles = {}, user_roles = {}, exclude_standard_groups = ["Team X"]
    } }
  }
  expect_failures = [var.projects]
}

run "key_pattern" {
  command = plan
  variables {
    project_key_pattern = "^other:"
  }
  expect_failures = [var.projects]
}

run "unknown_binding_alm" {
  command = plan
  variables {
    alm_keys = []
  }
  expect_failures = [var.projects]
}
