mock_provider "sonarqube" {}

variables {
  permission_sets     = { reader = ["codeviewer", "user"], admin = ["admin", "architectureadmin"] }
  standard_groups     = { sonar-users = "reader", sonar-admins = "admin" }
  standard_tags       = ["Managed"]
  project_key_pattern = "^acme:\\S+$"
  alm_keys            = ["gh"]
  gates               = { strict = { name = "Strict", is_default = true, editors = { groups = ["ignored"] } } }
  profiles = {
    "java/my-java" = {
      name  = "My Java", language = "java", editors = { groups = ["leads"] }
      rules = { activate = { "java:S100" = {} }, deactivate = ["java:S1186"] }
    }
  }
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
    condition     = keys(module.application) == ["app"] && keys(output.projects) == ["acme:a"]
    error_message = "no edition gating: configured views are planned"
  }
  assert {
    condition     = output.quality_gate_names == { strict = "Strict" } && output.quality_profile_names == { "java/my-java" = "My Java" }
    error_message = "slugs map to the names of the created gates and profiles"
  }
  assert {
    condition     = jsonencode(output.projects_resolved["acme:a"].group_permissions) == jsonencode({ sonar-admins = ["admin"], sonar-users = ["codeviewer", "user"] })
    error_message = "projects_resolved carries what module.project made of the conventions: ${jsonencode(output.projects_resolved["acme:a"])}"
  }
}
