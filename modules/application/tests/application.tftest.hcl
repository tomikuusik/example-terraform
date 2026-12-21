mock_provider "sonarqube" {}

run "an_application" {
  command = plan

  variables {
    key         = "shop"
    application = { name = "Shop", tags = ["web"], projects = ["a", "b"] }
  }

  assert {
    condition     = sonarqube_application.this.key == "shop" && sonarqube_application.this.name == "Shop" && sonarqube_application.this.projects == toset(["a", "b"])
    error_message = "the application with its projects"
  }
  assert {
    condition     = sonarqube_application.this.tags == toset(["web"])
    error_message = "the tags"
  }
}
