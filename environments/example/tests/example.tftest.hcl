# The committed terraform.auto.tfvars.json and projects/ as they are, against a mock provider.
mock_provider "sonarqube" {}

variables {
  secured_settings = { "sonar.auth.github.clientSecret.secured" = "fake" }
  alm_secrets      = { example-github = { client_secret = "fake", private_key = "fake" } }
}

run "plan" {
  command = plan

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
