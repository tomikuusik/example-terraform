mock_provider "sonarqube" {}

variables {
  secured_settings = { "sonar.auth.github.clientSecret.secured" = "fake" }
  alm_secrets      = { example-github = { client_secret = "fake", private_key = "fake" } }
}

run "plan" {
  command = plan

  assert {
    condition     = local.settings["sonar.core.serverBaseURL"] == "https://sonar-example.acme.example" && local.settings["sonar.dbcleaner.daysBeforeDeletingClosedIssues"] == "30" && !contains(keys(local.settings), "sonar.forceAuthentication")
    error_message = "settings merge by key: this root's win, null removes: ${jsonencode(local.settings)}"
  }
  assert {
    condition     = alltrue([for k in keys(local.base.settings) : contains(keys(local.settings), k) if k != "sonar.forceAuthentication"])
    error_message = "the base's other settings are kept: ${jsonencode(local.settings)}"
  }
  assert {
    condition     = jsonencode([local.multi_settings["sonar.global.exclusions"], local.standard_tags]) == jsonencode([["**/generated/**", "**/*.min.js"], ["example"]])
    error_message = "a list replaces the base's whole"
  }
  assert {
    condition     = jsonencode(local.permission_sets.auditor) == jsonencode(["codeviewer", "user"]) && alltrue([for k in keys(local.base.permission_sets) : contains(keys(local.permission_sets), k)])
    error_message = "the base's permission sets plus this root's: ${jsonencode(keys(local.permission_sets))}"
  }
  assert {
    condition     = local.permission_template_name == try(local.base.permission_template_name, local.defaults.permission_template_name)
    error_message = "unset here: the base's ${local.permission_template_name}"
  }
  assert {
    condition     = jsonencode(local.new_code_period) == jsonencode({ type = "NUMBER_OF_DAYS", value = "30" }) && local.sonar_host == "https://sonar-example.acme.example"
    error_message = "single values: this root's"
  }

  assert {
    condition     = jsonencode(module.platform.alm_keys) == jsonencode(["example-github", "legacy-github"])
    error_message = "the managed integration, then the key-only one: ${jsonencode(module.platform.alm_keys)}"
  }
  assert {
    condition     = jsonencode(output.projects_resolved["example:demo"].tags) == jsonencode(["demo", "example", "showcase"])
    error_message = "the project's tags and this environment's standard tag: ${jsonencode(output.projects_resolved["example:demo"])}"
  }
  assert {
    condition     = output.projects_resolved["example:demo"].group_roles["example-auditors"] == "auditor" && !contains(keys(output.projects_resolved["example:demo"].group_permissions), "example-auditors")
    error_message = "this root's standard group is on the project; public: codeviewer/user left out, so auditor grants nothing: ${jsonencode(output.projects_resolved["example:demo"])}"
  }
  assert {
    condition     = alltrue([for g, p in output.projects_resolved["example:demo"].group_permissions : !contains(p, "codeviewer") && !contains(p, "user")])
    error_message = "public: no group gets codeviewer or user: ${jsonencode(output.projects_resolved["example:demo"].group_permissions)}"
  }
}

run "misspelled_base_key_fails" {
  command = plan
  variables {
    base_file = "tests/unknown_key.base.json"
  }
  expect_failures = [output.platform_data_checked]
}

run "root_without_own_host_fails" {
  command = plan
  variables {
    sonar_host = null
  }
  expect_failures = [output.platform_data_checked]
}

run "only_main_targets_mains_instance" {
  command = plan
  variables {
    sonar_host = "https://sonar.acme.example"
  }
  expect_failures = [output.platform_data_checked]
}

run "examples_host_is_not_mains" {
  command = plan
  assert {
    condition     = local.sonar_host != local.main_host && local.main_host != null
    error_message = "example ${local.sonar_host} vs main ${local.main_host}"
  }
}

run "none_opts_out_of_base_new_code_period" {
  command = plan
  variables {
    new_code_period = { type = "NONE" }
  }
  assert {
    condition     = local.new_code_period == null
    error_message = "not managed: ${jsonencode(local.new_code_period)}"
  }
}

run "one_default_gate" {
  command = plan
  override_module {
    target  = module.gates
    outputs = { all = { strict = { name = "Strict", is_default = true }, lax = { name = "Lax", is_default = false } } }
  }
}

run "second_default_gate_fails" {
  command = plan
  override_module {
    target  = module.gates
    outputs = { all = { strict = { name = "Strict", is_default = true }, lax = { name = "Lax", is_default = true } } }
  }
  expect_failures = [output.platform_data_checked]
}
