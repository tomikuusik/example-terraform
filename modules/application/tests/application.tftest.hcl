mock_provider "sonarqube" {}

run "an_application" {
  command = plan

  variables {
    key      = "shop"
    name     = "Shop"
    projects = ["a", "b"]
  }

  assert {
    condition     = sonarqube_application.this.key == "shop" && sonarqube_application.this.projects == toset(["a", "b"])
    error_message = "the application with its projects"
  }
}
