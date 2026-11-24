# tofu test (from modules/stack, mise run modules:test): the conventions applied to the projects (standard
# groups and tags, permission sets), and gates, profiles, projects and views from the data files, as
# modules/data outputs them. Plan only, against a mock provider - no SonarQube.
mock_provider "sonarqube" {}

variables {
  conventions = {
    permission_sets     = { reader = ["codeviewer", "user"], admin = ["admin", "architectureadmin"] }
    standard_groups     = { sonar-users = "reader", sonar-admins = "admin" }
    standard_tags       = ["Managed"]
    project_key_pattern = "^acme:\\S+$"
  }
  alm = { gh = { managed = true } }
  quality = {
    gates           = { strict = { name = "Strict", is_default = true, editors = { groups = ["ignored"] } } } # extra attributes are dropped
    profiles        = { "java/my-java" = { name = "My Java", language = "java" } }
    profile_editors = {}
  }
  projects = {
    "acme:a" = {
      key         = "acme:a", name = "A", visibility = "private", quality_gate = "Strict", quality_profiles = { java = "My Java" }
      settings    = {}, multi_settings = {}, field_settings = {}, links = {}, main_branch = null, new_code_period = null
      binding     = { alm = "gh", repository = "acme/a" }
      group_roles = {}, user_roles = {}, exclude_standard_groups = [], tags = ["team1", "Service 1"], team = "s1"
    }
  }
  views = { applications = { app = { name = "App", projects = ["acme:a"] } }, portfolios = {} }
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
    views = { applications = {}, portfolios = {} }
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
    conventions = { permission_sets = {}, standard_groups = {}, standard_tags = [], project_key_pattern = "^other:" }
  }
  expect_failures = [var.projects]
}

run "unknown_binding_alm" {
  command = plan
  variables {
    alm = {}
  }
  expect_failures = [var.projects]
}
