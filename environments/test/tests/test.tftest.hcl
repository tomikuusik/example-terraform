mock_provider "sonarqube" {}

run "plan" {
  command = plan

  assert {
    condition     = var.sonar_host == "https://sonar-test.acme.example" && var.settings["sonar.core.serverBaseURL"] == "https://sonar-test.acme.example"
    error_message = "this root's instance: ${var.sonar_host}"
  }
  assert {
    condition     = var.settings["sonar.forceAuthentication"] == "true" && var.permission_template_name == "Default template"
    error_message = "its own platform data: ${jsonencode(var.settings)}"
  }
  assert {
    condition     = keys(output.projects_resolved) == keys(local.projects)
    error_message = "every project of data/projects, through teams.tf"
  }
}
