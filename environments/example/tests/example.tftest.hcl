mock_provider "sonarqube" {}

variables {
  secured_settings = { "sonar.auth.github.clientSecret.secured" = "fake" }
  alm_secrets      = { example-github = { client_secret = "fake", private_key = "fake" } }
}

run "plan" {
  command = plan

  assert {
    condition     = var.settings["sonar.core.serverBaseURL"] == "https://sonar-example.acme.example" && var.settings["sonar.dbcleaner.daysBeforeDeletingClosedIssues"] == "30" && !contains(keys(var.settings), "sonar.forceAuthentication")
    error_message = "this root's settings: ${jsonencode(var.settings)}"
  }
  assert {
    condition     = jsonencode([var.multi_settings["sonar.global.exclusions"], var.standard_tags]) == jsonencode([["**/generated/**", "**/*.min.js"], ["example"]])
    error_message = "this root's lists"
  }
  assert {
    condition     = jsonencode(var.permission_sets.auditor) == jsonencode(["codeviewer", "user"])
    error_message = "this root's permission sets: ${jsonencode(keys(var.permission_sets))}"
  }
  assert {
    condition     = jsonencode(var.new_code_period) == jsonencode({ type = "NUMBER_OF_DAYS", value = "30" }) && var.sonar_host == "https://sonar-example.acme.example"
    error_message = "this root's new-code period and host"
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
    condition     = var.sonar_host != local.prod_host && local.prod_host != null
    error_message = "example ${var.sonar_host} vs prod ${local.prod_host}"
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
