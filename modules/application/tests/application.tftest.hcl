mock_provider "sonarqube" {}

variables {
  key      = "app"
  name     = "App"
  projects = ["acme:a", "acme:b"]
}

run "application" {
  command = plan
  assert {
    condition     = output.key == "app" && sonarqube_application.this.visibility == "private" && length(sonarqube_application.this.projects) == 2
    error_message = "a private application with its projects"
  }
}
