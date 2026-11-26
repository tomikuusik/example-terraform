# The committed base.tfvars.json, this root's terraform.auto.tfvars.json over it, and projects/, against a mock provider.
mock_provider "sonarqube" {}

variables {
  secured_settings = { "sonar.auth.github.clientSecret.secured" = "fake" }
  alm_secrets      = { example-github = { client_secret = "fake", private_key = "fake" } }
}

run "plan" {
  command = plan

  assert {
    condition = local.settings == {
      "sonar.core.serverBaseURL"                       = "https://sonar-example.acme.example"
      "sonar.forceAuthentication"                      = "true"
      "sonar.dbcleaner.daysBeforeDeletingClosedIssues" = "30"
    }
    error_message = "settings merge by key: the base's kept, this root's win, null removes: ${jsonencode(local.settings)}"
  }
  assert {
    condition     = jsonencode([local.multi_settings["sonar.global.exclusions"], local.standard_tags]) == jsonencode([["**/generated/**", "**/*.min.js"], ["example"]])
    error_message = "a list replaces the base's whole"
  }
  assert {
    condition     = keys(local.permission_sets) == ["admin", "auditor", "developer", "reader", "scanner"] && local.permission_template_name == "Default template"
    error_message = "the base's permission sets plus this root's; unset: the base's: ${jsonencode(keys(local.permission_sets))}"
  }
  assert {
    condition     = local.new_code_period.type == "NUMBER_OF_DAYS" && local.sonar_host == "https://sonar-example.acme.example"
    error_message = "single values: this root's"
  }

  assert {
    condition     = module.platform.alm_keys == ["example-github", "legacy-github"]
    error_message = "the managed integration, then the key-only one: ${jsonencode(module.platform.alm_keys)}"
  }
  assert {
    condition     = output.projects_resolved["example:demo"].visibility == "public" && contains(output.projects_resolved["example:demo"].tags, "example")
    error_message = "the override and the standard tag apply: ${jsonencode(output.projects_resolved["example:demo"])}"
  }
  assert {
    condition     = jsonencode(output.projects_resolved["example:demo"].group_permissions) == jsonencode({ sonar-administrators = ["admin", "issueadmin", "scan", "securityhotspotadmin"] })
    error_message = "the standard groups; public: codeviewer/user left out, so reader and auditor grant nothing: ${jsonencode(output.projects_resolved["example:demo"].group_permissions)}"
  }
}
