# The test instance: the same data/ as environments/main, the committed base.tfvars.json with this root's
# terraform.auto.tfvars.json over it, against a mock provider.
mock_provider "sonarqube" {}

run "plan" {
  command = plan

  assert {
    condition     = local.sonar_host == "https://sonar-test.acme.example" && local.settings["sonar.core.serverBaseURL"] == "https://sonar-test.acme.example"
    error_message = "this root's instance, not the base's: ${local.sonar_host}"
  }
  assert {
    condition     = local.settings["sonar.forceAuthentication"] == "true" && local.permission_template_name == "Default template"
    error_message = "everything else comes from the base: ${jsonencode(local.settings)}"
  }
  assert {
    condition     = keys(output.projects_resolved) == keys(local.projects)
    error_message = "every project of data/projects, through teams.tf"
  }
}
